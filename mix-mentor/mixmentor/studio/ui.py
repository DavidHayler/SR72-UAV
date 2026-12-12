"""The Studio tab: import stems (Audacity, Suno, any DAW), analyse them, tune the vocal, A/B the result."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from mixmentor import analysis as an
from mixmentor.studio import pitch
from mixmentor.charts import pitch_chart
from mixmentor.studio.abplayer import ab_player_html
from mixmentor.studio.project import ROLES, Project

VOCAL_ROLES = ("lead_vocal", "backing_vocals")


# ---------------------------------------------------------------- helpers

def _quick_stem_analysis(y: np.ndarray, sr: int) -> dict:
    if y.shape[0] == 1:
        y = np.vstack([y, y])
    loud, _ = an.loudness_and_dynamics(y, sr)
    spec, _ = an.spectrum(y, sr)
    ster, _ = an.stereo(y, sr)
    return {
        "lufs": loud["integrated_lufs"], "true_peak": loud["true_peak_dbtp"], "plr": loud["plr_db"],
        "crest": loud["crest_factor_median_db"],
        "bands_pct": {k: v["energy_pct"] for k, v in spec["bands"].items()},
        "centroid_hz": spec["spectral_centroid_hz"],
        "width_db": ster.get("side_to_mid_db"), "correlation": ster.get("phase_correlation_mean"),
    }


def _stereo(y: np.ndarray) -> np.ndarray:
    return np.vstack([y, y]) if y.shape[0] == 1 else y[:2]


def _sum_stems(proj: Project, replace: dict[str, np.ndarray] | None = None):
    """Sum all stems at their original levels (no mixing decisions yet)."""
    replace = replace or {}
    total, sr = None, None
    for s in proj.meta["stems"]:
        y, sr = (replace[s["file"]], s["sample_rate"]) if s["file"] in replace else proj.load(s["file"])
        y = _stereo(y)
        if total is None:
            total = np.zeros((2, y.shape[1]), dtype=np.float32)
        if y.shape[1] > total.shape[1]:
            total = np.pad(total, ((0, 0), (0, y.shape[1] - total.shape[1])))
        total[:, : y.shape[1]] += y
    return total, sr


@st.cache_data(show_spinner=False, max_entries=8)
def _key_hint(project_folder: str, files: tuple[str, ...], bounce: str | None) -> tuple[int, str] | None:
    proj = Project(Path(project_folder))
    inst = [s for s in proj.meta["stems"] if s["role"] not in VOCAL_ROLES and s["file"] in files]
    if inst:
        total = None
        for s in inst:
            y, sr = proj.load(s["file"])
            m = y.mean(axis=0)
            total = m if total is None else total[: len(m)] + m[: len(total)]
        return pitch.detect_key(total, sr)
    if bounce:
        y, sr = proj.load(bounce)
        return pitch.detect_key(y, sr)
    return None


# ---------------------------------------------------------------- main

def render_studio():
    st.header("🎛️ Studio")
    st.caption("Import your stems (exported from Audacity, Suno or any DAW), tune the vocal gently, and compare before and after. "
               "Your original files are stored read-only and never changed.")

    # ---------------- project
    names = Project.list_all()
    c1, c2 = st.columns([2, 1])
    choice = c1.selectbox("Project", ["➕ New project…"] + names, index=len(names) if names else 0)
    if choice == "➕ New project…":
        new_name = c2.text_input("New project name", placeholder="e.g. Rainwater")
        if c2.button("Create"):
            if new_name.strip():
                Project.create(new_name.strip())
                st.rerun()
            else:
                c2.warning("Type a project name first.")
        return
    proj = Project.open(choice)

    # ---------------- import
    with st.expander("1 · Import stems and the original mix", expanded=not proj.meta["stems"]):
        bounce_up = st.file_uploader("Optional: the original full mix (e.g. your Audacity mixdown or Suno full song) — kept untouched as the reference",
                                     type=["wav", "mp3", "flac", "aiff", "aif", "ogg"], key=f"bounce_{choice}")
        stems_up = st.file_uploader("Stems — one file per track (in Audacity: File → Export Audio → Multiple files, split by track)", type=["wav", "flac", "mp3", "aiff", "aif", "ogg"],
                                    accept_multiple_files=True, key=f"stems_{choice}")
        if st.button("Import", type="primary", disabled=not (bounce_up or stems_up)):
            with st.spinner("Copying files into the project (read-only)…"):
                if bounce_up:
                    proj.import_bounce(bounce_up.name, bounce_up.getvalue())
                for f in stems_up or []:
                    proj.import_stem(f.name, f.getvalue())
            st.rerun()

    bad = proj.verify_originals()
    if bad:
        st.error("These original files changed or went missing since import: " + ", ".join(bad))
    elif proj.meta["bounce"] or proj.meta["stems"]:
        st.success("🔒 Originals verified untouched (SHA-256 fingerprint matches import)."
                   + (f" Bounce: {proj.meta['bounce']['file']}" if proj.meta["bounce"] else " No bounce imported yet."))

    if not proj.meta["stems"]:
        st.info("Import at least a vocal stem to get started.")
        return

    # ---------------- stems table
    st.subheader("2 · Stems")
    durs = [s["duration_s"] for s in proj.meta["stems"]]
    rates = {s["sample_rate"] for s in proj.meta["stems"]}
    if max(durs) - min(durs) > 0.05:
        st.warning("The stems are different lengths, so some may be out of sync. Stems should all start at "
                   "0:00 of the song. In Audacity, check every track starts at the very beginning (fill any gap "
                   "with Generate → Silence) before exporting, then import again.")
    if len(rates) > 1:
        st.warning(f"The stems use different sample rates ({', '.join(map(str, sorted(rates)))} Hz). "
                   "Export them all at the same rate (Audacity: Project Rate, bottom left).")
    rows = []
    for s in proj.meta["stems"]:
        a = s.get("analysis") or {}
        b = a.get("bands_pct", {})
        rows.append({"File": s["file"], "Role": s["role"], "Length (s)": s["duration_s"],
                     "LUFS": a.get("lufs"), "True peak": a.get("true_peak"), "PLR": a.get("plr"),
                     "Low %": b.get("low"), "Mids %": b.get("mids"), "High-mids %": b.get("high_mids"),
                     "Width (S/M dB)": a.get("width_db")})
    edited = st.data_editor(
        pd.DataFrame(rows), hide_index=True, use_container_width=True, key=f"stems_tbl_{choice}",
        disabled=[c for c in rows[0] if c != "Role"],
        column_config={"Role": st.column_config.SelectboxColumn("Role", options=ROLES, required=True)},
    )
    for _, r in edited.iterrows():
        cur = next(s for s in proj.meta["stems"] if s["file"] == r["File"])
        if cur["role"] != r["Role"]:
            proj.set_role(r["File"], r["Role"])
            st.rerun()
    if st.button("Analyse all stems"):
        prog = st.progress(0.0)
        for i, s in enumerate(proj.meta["stems"]):
            y, sr = proj.load(s["file"])
            s["analysis"] = _quick_stem_analysis(y, sr)
            prog.progress((i + 1) / len(proj.meta["stems"]), text=f"Analysed {s['file']}")
        proj.save()
        st.rerun()

    # ---------------- pitch
    st.subheader("3 · Gentle vocal pitch correction")
    vocals = [s for s in proj.meta["stems"] if s["role"] in VOCAL_ROLES]
    if not vocals:
        st.warning("No stem has the role lead_vocal or backing_vocals. Set one in the table above.")
        return
    vfile = st.selectbox("Vocal stem", [s["file"] for s in vocals])

    saved = proj.meta.get("pitch_settings") or {}
    k1, k2 = st.columns(2)
    key_opts = ["Auto (from the instrumental stems)"] + pitch.NOTE_NAMES
    key_sel = k1.selectbox("Key", key_opts, index=key_opts.index(saved.get("key_label", key_opts[0]))
                           if saved.get("key_label") in key_opts else 0)
    scale_opts = ["auto", "major", "minor", "chromatic"]
    scale_sel = k2.selectbox("Scale", scale_opts, index=scale_opts.index(saved.get("scale", "auto")),
                             help="Chromatic = snap to the nearest semitone, ignoring the key.")
    s1, s2, s3 = st.columns(3)
    strength = s1.slider("Strength", 0, 100, int(saved.get("strength", 0.6) * 100), 5,
                         help="How far each off note moves toward its target. 50–70% sounds natural.") / 100
    deadband = s2.slider("Leave alone if within (cents)", 0, 30, int(saved.get("deadband_cents", 12)),
                         help="Notes this close to pitch are not touched at all.")
    maxc = s3.slider("Ignore notes further off than (cents)", 30, 100, int(saved.get("max_correction_cents", 70)),
                     help="Big deviations are usually intentional (slides, blue notes) — they are left alone.")
    s4, s5 = st.columns(2)
    drift = s4.slider("Steady wandering pitch inside notes", 0, 100, int(saved.get("drift", 0.25) * 100), 5,
                      help="Evens out slow drift within a held note. Vibrato is never touched.") / 100
    retune = s5.slider("Note-start ease-in (ms)", 10, 200, int(saved.get("retune_ms", 70)), 10,
                       help="Longer = scoops into notes stay natural. Shorter = tighter, more 'tuned' sound.")
    settings = pitch.PitchSettings(
        key_root=None if key_sel.startswith("Auto") else pitch.NOTE_NAMES.index(key_sel),
        scale=scale_sel, strength=strength, deadband_cents=deadband, max_correction_cents=maxc,
        drift=drift, retune_ms=retune,
    )
    if settings.key_root is not None and settings.scale == "auto":
        settings.scale = "major"

    vkey = f"pa::{proj.folder}::{vfile}"
    if st.button("Analyse vocal pitch", type="primary"):
        y, sr = proj.load(vfile)
        bar = st.progress(0.0, text="Tracking pitch…")
        hint = _key_hint(str(proj.folder), tuple(s["file"] for s in proj.meta["stems"]),
                         proj.meta["bounce"]["file"] if proj.meta["bounce"] else None)
        st.session_state[vkey] = pitch.analyse_vocal(y, sr, settings, key_hint=hint,
                                                     progress=lambda p: bar.progress(p, text="Tracking pitch…"))
        st.session_state[vkey + "::hint"] = hint
        bar.empty()

    pa: pitch.PitchAnalysis | None = st.session_state.get(vkey)
    if pa is None:
        st.caption("Click **Analyse vocal pitch** — about 5 seconds per minute of vocal.")
        return

    # Settings changes re-plan instantly without re-tracking.
    pitch.assign_key(pa, settings, st.session_state.get(vkey + "::hint"))
    pitch.plan_correction(pa, settings)
    summ = pa.summary()

    m = st.columns(5)
    m[0].metric("Key used", summ["key"], help=summ["key_source"])
    m[1].metric("Notes found", summ["notes_found"])
    m[2].metric("Median off (cents)", summ["median_abs_cents_off"])
    m[3].metric("Notes to correct", summ["notes_corrected"])
    m[4].metric("Avg. correction (c)", summ["mean_correction_cents"])
    st.caption(f"Key {summ['key_source']}. {summ['pct_notes_within_10c']}% of notes are already within 10 cents; "
               f"{summ['notes_with_vibrato']} notes have vibrato (median depth "
               f"{summ['median_vibrato_depth_cents'] or '–'} cents), which is kept as sung.")
    st.plotly_chart(pitch_chart(pa), use_container_width=True)
    with st.expander("Note by note"):
        df = pd.DataFrame([n.as_row() for n in pa.notes])
        if not df.empty:
            df["status"] = np.where(df["correction_cents"].abs() > 0.5, "🎯 corrected",
                                    np.where(df["sung_cents_off"].abs() > maxc, "🎨 left (intentional?)",
                                             "✅ left (in tune)"))
        st.dataframe(df, hide_index=True, use_container_width=True)

    if st.button("Render corrected vocal", type="primary"):
        with st.spinner("Rendering (PSOLA, formant-preserving)…"):
            y, sr = proj.load(vfile)
            out = pitch.render_correction(y, sr, pa)
            sd = pitch.settings_dict(settings) | {"key_label": key_sel, "scale": scale_sel}
            proj.meta["pitch_settings"] = sd
            proj.write_render(f"{vfile.rsplit('.', 1)[0]}-tuned", out, sr, kind="tuned_vocal",
                              source=vfile, settings=sd | {"summary": summ})
        st.rerun()

    # ---------------- A/B
    st.subheader("4 · Before / after (A/B)")
    r = proj.latest_render("tuned_vocal", vfile)
    if not r:
        st.caption("Render the corrected vocal to compare.")
        return
    st.caption(f"Latest render: {r['file']} ({r['created'].replace('T', ' ')})")
    match = st.checkbox("Loudness-match B to A (recommended for fair comparisons)", value=True)
    y_orig, sr = proj.load(vfile)
    y_tuned, _ = proj.load(r["file"], from_renders=True)
    mode = st.radio("Compare", ["Vocal on its own", "In the song"], horizontal=True)
    if mode == "Vocal on its own":
        st.components.v1.html(ab_player_html(y_orig, y_tuned, sr, "original vocal", "tuned vocal", match), height=110)
    else:
        song_b, sr_b = _sum_stems(proj, {vfile: y_tuned})
        if proj.meta["bounce"]:
            song_a, sr_a = proj.load(proj.meta["bounce"]["file"])
            label_a = "original mix (untouched)"
        else:
            song_a, sr_a = _sum_stems(proj)
            label_a = "stems as imported"
        if sr_a != sr_b:
            st.warning("The bounce and stems have different sample rates; comparing against the stems instead.")
            song_a, label_a = _sum_stems(proj)[0], "stems as imported"
        st.components.v1.html(ab_player_html(_stereo(song_a), song_b, sr_b, label_a,
                                             "stems with tuned vocal (no mixing yet)", match), height=110)
        st.caption("The mixing engine (EQ, compression, balance, unmasking) comes next — "
                   "this comparison sums the stems at their original levels.")
    with open(proj.folder / "renders" / r["file"], "rb") as f:
        st.download_button("Download tuned vocal (32-bit WAV)", f, file_name=r["file"])

"""Intelligent Vocal and Music Mixing Studio (includes Mix Mentor).

Desktop:    python desktop.py      (opens in its own window)

Run with:   streamlit run app.py
"""
from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path

import anthropic
import numpy as np
import pandas as pd
import streamlit as st

from mixmentor import charts, history
from mixmentor.analysis import HAS_ESSENTIA, analyse_file
from mixmentor.compare import average_curve, compare
from mixmentor.feedback import api_key_present, build_user_message, stream_feedback
from mixmentor.genres import DEFAULT_PROFILE, PROFILES, check_targets
from mixmentor.studio.ui import render_studio

st.set_page_config(page_title="Intelligent Vocal and Music Mixing Studio", page_icon="🎚️", layout="wide")

AUDIO_TYPES = ["wav", "mp3"]


# ---------------------------------------------------------------- helpers

def _analyse_bytes(data: bytes, name: str, status=None) -> dict:
    """Analyse uploaded audio bytes. Returns a JSON-friendly payload incl. chart curves."""
    suffix = Path(name).suffix or ".wav"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
        f.write(data)
        tmp = f.name
    try:
        ta = analyse_file(tmp, name, progress=(lambda m: status.update(label=f"{name}: {m}…")) if status else None)
    finally:
        os.unlink(tmp)
    return {
        "analysis": ta.to_dict(),
        "curves": {k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in ta.curves.items()},
    }


@st.cache_data(show_spinner=False, max_entries=20)
def analyse_cached(data: bytes, name: str, _digest: str) -> dict:
    return _analyse_bytes(data, name)


def analyse_upload(upload, status) -> dict:
    data = upload.getvalue()
    digest = hashlib.sha1(data).hexdigest()
    status.update(label=f"Analysing {upload.name}… (this can take a minute)")
    return analyse_cached(data, upload.name, digest)


def analyse_library_ref(path: Path, status) -> dict:
    cached = history.cached_reference_analysis(path)
    if cached:
        return cached
    status.update(label=f"Analysing reference {path.name} (first time only)…")
    payload = _analyse_bytes(path.read_bytes(), path.name)
    history.cache_reference_analysis(path, payload)
    return payload


# ---------------------------------------------------------------- sidebar

with st.sidebar:
    st.title("🎚️ Mixing Studio")
    st.caption("Mix Mentor settings (used by the feedback tab):")
    if api_key_present():
        st.success("Anthropic API key found.")
    else:
        st.error(
            "No API key found. Close the app, set the `ANTHROPIC_API_KEY` environment variable "
            "(see README), then start it again. You can still run the analysis without it."
        )

    profile_name = st.selectbox("Genre profile", list(PROFILES), index=list(PROFILES).index(DEFAULT_PROFILE))
    profile = PROFILES[profile_name]
    effort = st.select_slider(
        "Feedback depth", options=["low", "medium", "high", "xhigh"], value="high",
        help="Higher = more thorough feedback, but slower and costs more.",
    )
    st.caption("Essentia: " + ("installed ✅" if HAS_ESSENTIA else "not installed (optional)"))

    st.divider()
    st.subheader("⭐ Favourite references")
    st.caption("Saved here once, reusable in every session.")
    new_refs = st.file_uploader("Add to library", type=AUDIO_TYPES, accept_multiple_files=True, key="lib_upload")
    if new_refs and st.button("Save to library"):
        for r in new_refs:
            history.save_reference(r.name, r.getvalue())
        st.success(f"Saved {len(new_refs)} reference(s).")
        st.rerun()
    library = history.list_references()
    chosen_lib = st.multiselect("Use these references", [p.name for p in library])
    if library:
        with st.expander("Remove a reference"):
            to_del = st.selectbox("Reference", [p.name for p in library], key="del_ref")
            if st.button("Delete", type="secondary"):
                history.delete_reference(history.REFS_DIR / to_del)
                st.rerun()

tab_studio, tab_analyse, tab_progress = st.tabs(
    ["🎛️ Studio (stems)", "🎧 Mix Mentor feedback", "📈 Progress across versions"])

with tab_studio:
    render_studio()

# ---------------------------------------------------------------- analyse tab

with tab_analyse:
    c1, c2 = st.columns(2)
    known_songs = history.list_songs()
    song = c1.text_input("Song title", value=known_songs[-1] if known_songs else "",
                         placeholder="e.g. Rainwater", help="Versions of the same song are grouped for progress tracking.")
    version = c2.text_input("Version label", placeholder="e.g. Mix v3 – less comp on vocal")

    mix_file = st.file_uploader("Drop your mix here (WAV or MP3)", type=AUDIO_TYPES, key="mix")
    extra_refs = st.file_uploader("Optional: one-off reference track(s) for this session",
                                  type=AUDIO_TYPES, accept_multiple_files=True, key="refs")
    notes = st.text_area("Anything Mix Mentor should know?",
                         placeholder="e.g. Recorded in my living room with one LDC and a pair of SDCs. "
                                     "I'm worried the vocal is buried in the chorus.")

    if st.button("1 · Analyse", type="primary", disabled=mix_file is None):
        with st.status("Analysing…", expanded=False) as status:
            mix = analyse_upload(mix_file, status)
            refs = [analyse_upload(r, status) for r in extra_refs or []]
            refs += [analyse_library_ref(history.REFS_DIR / n, status) for n in chosen_lib]
            status.update(label="Analysis complete", state="complete")
        st.session_state["result"] = {"mix": mix, "refs": refs, "song": song, "version": version}
        st.session_state.pop("feedback", None)

    result = st.session_state.get("result")
    if result:
        mix, refs = result["mix"], result["refs"]
        a = mix["analysis"]
        s = a["summary"]
        L, M = s["loudness"], s["musical"]

        st.subheader(f"Analysis: {a['name']}")
        m = st.columns(6)
        m[0].metric("Loudness (LUFS)", L["integrated_lufs"])
        m[1].metric("True peak (dBTP)", L["true_peak_dbtp"])
        m[2].metric("PLR (dB)", L["plr_db"], help="Peak-to-loudness ratio. Higher = more dynamic.")
        m[3].metric("Loudness range (LU)", L["loudness_range_lu"])
        m[4].metric("Tempo (BPM)", round(M["tempo_bpm"]) if M["tempo_bpm"] else "–")
        m[5].metric("Key", M.get("key_essentia") or M["key"])

        targets = check_targets(s, profile)
        st.dataframe(pd.DataFrame(targets), hide_index=True, use_container_width=True)

        ref_label = refs[0]["analysis"]["name"] if len(refs) == 1 else f"Average of {len(refs)} references"
        ref_curve = average_curve([(np.array(r["curves"]["spec_freqs"]), np.array(r["curves"]["spec_db"])) for r in refs])
        cv = mix["curves"]
        st.plotly_chart(charts.spectrum_chart(a["name"], cv["spec_freqs"], cv["spec_db"], ref_curve, ref_label),
                        use_container_width=True)
        g1, g2 = st.columns(2)
        g1.plotly_chart(charts.band_chart(a["name"], s["spectrum"]["bands"],
                                          refs[0]["analysis"]["summary"]["spectrum"]["bands"] if refs else None,
                                          refs[0]["analysis"]["name"] if refs else "Reference"),
                        use_container_width=True)
        g2.plotly_chart(charts.loudness_chart(cv["st_times"], cv["st_lufs"], profile["targets"]["integrated_lufs"],
                                              M.get("sections")), use_container_width=True)
        if cv.get("corr_times"):
            st.plotly_chart(charts.correlation_chart(cv["corr_times"], cv["corr_values"]), use_container_width=True)

        comparisons = [compare(a, r["analysis"]) for r in refs]
        with st.expander("All measurements (raw numbers)"):
            st.json(s, expanded=False)
            for c in comparisons:
                st.markdown(f"**vs {c['reference']}**")
                st.json(c, expanded=False)

        # ------------------------------------------------ Claude feedback
        st.divider()
        st.subheader("2 · Mix Mentor's feedback")
        song_name = result["song"] or "Untitled song"
        prev = history.latest_feedback(song_name)
        use_prev = st.checkbox("Compare with my feedback on the previous version of this song",
                               value=bool(prev), disabled=not prev)

        if st.button("Get feedback", type="primary", disabled=not api_key_present()):
            msg = build_user_message(
                mix=a,
                profile=profile,
                target_checks=targets,
                references=[r["analysis"] for r in refs],
                comparisons=comparisons,
                notes=notes,
                previous_feedback=prev if use_prev else None,
            )
            try:
                with st.spinner("Listening to the meters…"):
                    text = st.write_stream(stream_feedback(msg, effort=effort))
                st.session_state["feedback"] = text
                path = history.save_session(
                    song_name,
                    result["version"] or a["name"],
                    {"mix_file": a["name"], "genre_profile": profile_name, "analysis": a,
                     "references": [r["analysis"]["name"] for r in refs], "comparisons": comparisons,
                     "target_checks": targets, "notes": notes, "feedback": text},
                )
                st.success(f"Saved to {path.parent.name}/{path.name}")
            except anthropic.AuthenticationError:
                st.error("The API key was rejected. Check ANTHROPIC_API_KEY is correct.")
            except anthropic.RateLimitError:
                st.error("Rate limited by the API. Wait a minute and try again.")
            except anthropic.APIStatusError as e:
                st.error(f"API error {e.status_code}: {e.message}")
            except anthropic.APIConnectionError:
                st.error("Couldn't reach the Anthropic API. Check your internet connection.")
        elif st.session_state.get("feedback"):
            st.markdown(st.session_state["feedback"])

        if st.session_state.get("feedback"):
            st.download_button("Download feedback (.md)", st.session_state["feedback"],
                               file_name=f"{history.slug(song_name)}-{history.slug(result['version'] or 'mix')}.md")

# ---------------------------------------------------------------- progress tab

with tab_progress:
    songs = history.list_songs()
    if not songs:
        st.info("No saved sessions yet. Analyse a mix and get feedback — it's saved automatically.")
    else:
        pick = st.selectbox("Song", songs, index=len(songs) - 1)
        sessions = history.load_sessions(pick)
        rows = []
        for sess in sessions:
            sm = sess["analysis"]["summary"]
            rows.append({
                "Version": sess["version"],
                "Saved": sess["saved_at"].replace("T", " "),
                "LUFS": sm["loudness"]["integrated_lufs"],
                "True peak": sm["loudness"]["true_peak_dbtp"],
                "PLR": sm["loudness"]["plr_db"],
                "LRA": sm["loudness"]["loudness_range_lu"],
                "Crest": sm["loudness"]["crest_factor_median_db"],
                "Tilt dB/oct": sm["spectrum"]["spectral_tilt_db_per_octave"],
                "Mud 100–250": sm["spectrum"]["focus_zones_db_rel"]["boom_mud_100_250"],
                "Harsh 2–5k": sm["spectrum"]["focus_zones_db_rel"]["harshness_2k_5k"],
                "Tuning suspicion": sm["vocals"].get("pitch", {}).get("pitch_correction_suspicion", "–"),
            })
        df = pd.DataFrame(rows)
        st.dataframe(df, hide_index=True, use_container_width=True)

        labels = [f"{i + 1}. {v}" for i, v in enumerate(df["Version"])]
        p1, p2 = st.columns(2)
        prof_targets = PROFILES[sessions[-1].get("genre_profile", DEFAULT_PROFILE)]["targets"] \
            if sessions[-1].get("genre_profile") in PROFILES else PROFILES[DEFAULT_PROFILE]["targets"]
        p1.plotly_chart(charts.progress_chart(labels, df["LUFS"].tolist(), "Integrated loudness", " LUFS",
                                              prof_targets["integrated_lufs"]), use_container_width=True)
        p2.plotly_chart(charts.progress_chart(labels, df["PLR"].tolist(), "Peak-to-loudness ratio (dynamics)", " dB"),
                        use_container_width=True)

        st.subheader("Feedback history")
        for sess in reversed(sessions):
            with st.expander(f"{sess['version']} — {sess['saved_at'].replace('T', ' ')}"):
                st.markdown(sess.get("feedback", "_No feedback saved._"))

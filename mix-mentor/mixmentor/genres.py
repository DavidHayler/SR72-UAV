"""Genre profiles: targets for the meters and guidance for Claude's voice.

To add your own style, copy the dict below, change the values and add it to PROFILES.
"""

UNPLUGGED_90S = {
    "name": "90s Alt Rock — Unplugged / Acoustic Session",
    "targets": {
        "integrated_lufs": (-16.0, -14.0),
        "true_peak_dbtp_max": -1.0,
        "plr_db_min": 11.0,  # below this the mix is getting squashed
        "loudness_range_lu": (6.0, 14.0),
        "crest_factor_median_db_min": 11.0,
        "spectral_tilt_db_per_octave": (-5.5, -3.0),
        "phase_correlation_min": 0.3,
    },
    "guidance": """\
GENRE AND AESTHETIC: 90s alternative rock in stripped-back, acoustic "unplugged" session style —
think live-to-tape TV acoustic sessions of the era: a band in a room, acoustic guitars, upfront
emotional vocals, occasional cello or strings, brushed or sparse drums, real room sound.

PRIORITIES (in order):
1. Warmth and natural tone over loudness. Target roughly -14 to -16 LUFS integrated with healthy
   dynamics (PLR ~11 dB or more, crest factor not squashed, real loudness range between quiet verses
   and fuller choruses). Flag over-compression or limiting clearly — it is the #1 way to ruin this sound.
2. The vocal is raw, emotional and upfront. Imperfections are character. Flag heavy or obvious pitch
   correction, over-tuned or robotic vocals, over-de-essed or over-compressed vocals. Use the pitch
   heuristics as evidence, but say how confident you are — they come from the full mix.
3. Acoustic guitars: full-bodied but not boomy. Check 100–250 Hz for mud/boom (proximity effect,
   soundhole boom, too many overlapping low-mids) and 2–5 kHz for pick harshness and string zing.
4. Space: encourage natural room ambience (room mics, short plates or real-room-style reverbs, early
   reflections) instead of big, long, obviously artificial reverbs or washy halls.
5. Flag anything that sounds too glossy, electronic, hyped or modern-pop polished: excessive air
   boost, a flat/bright spectral tilt, hyper-wide stereo, sub-bass that an acoustic band wouldn't
   produce, gridded/quantised feel, heavy bus limiting.

ARRANGEMENT VOCABULARY to draw on where it serves the song: cello or a small string section
(sustained lines under the chorus, counter-melody in the last chorus), sparse percussion (shaker,
tambourine, cajón, kick drum played with a mallet), brushed drums, upright or acoustic bass, a second
acoustic in a different tuning or capo position, mandolin or 12-string for shimmer, piano or
harmonium pads, organ swells, and especially vocal harmonies — a close third or a high octave
double in choruses, gang/backing vocals near the end. Dynamics through arrangement: strip back
verse two, drop to vocal + one guitar for a bridge, build the final chorus with players not plugins.

REFERENCE POINTS: talk in terms an engineer from that era would use (ribbon and LDC mics, room mics,
tape/console warmth, gentle opto compression, minimal bus processing), but give modern DAW-friendly
settings too.""",
}

GENERAL = {
    "name": "General (no specific genre)",
    "targets": {
        "integrated_lufs": (-14.0, -9.0),
        "true_peak_dbtp_max": -1.0,
        "plr_db_min": 8.0,
        "loudness_range_lu": (4.0, 12.0),
        "crest_factor_median_db_min": 8.0,
        "spectral_tilt_db_per_octave": (-5.0, -2.5),
        "phase_correlation_min": 0.2,
    },
    "guidance": "No specific genre. Judge the mix against modern professional standards for its apparent style.",
}

PROFILES = {p["name"]: p for p in (UNPLUGGED_90S, GENERAL)}
DEFAULT_PROFILE = UNPLUGGED_90S["name"]


def check_targets(summary: dict, profile: dict) -> list[dict]:
    """Quick pass/flag table so the user sees the basics even before Claude answers."""
    t = profile["targets"]
    L, S, St = summary["loudness"], summary["spectrum"], summary.get("stereo", {})
    rows = []

    def add(metric, value, target, ok, unit=""):
        rows.append({"Metric": metric, "Value": f"{value}{unit}" if value is not None else "–",
                     "Target": target, "Status": "✅ OK" if ok else "⚠️ Check"})

    lo, hi = t["integrated_lufs"]
    v = L["integrated_lufs"]
    add("Integrated loudness", v, f"{lo} to {hi} LUFS", v is not None and lo <= v <= hi, " LUFS")
    v = L["true_peak_dbtp"]
    add("True peak", v, f"≤ {t['true_peak_dbtp_max']} dBTP", v is not None and v <= t["true_peak_dbtp_max"], " dBTP")
    v = L["plr_db"]
    add("Peak-to-loudness (PLR)", v, f"≥ {t['plr_db_min']} dB", v is not None and v >= t["plr_db_min"], " dB")
    lo, hi = t["loudness_range_lu"]
    v = L["loudness_range_lu"]
    add("Loudness range (LRA)", v, f"{lo} to {hi} LU", v is not None and lo <= v <= hi, " LU")
    v = L["crest_factor_median_db"]
    add("Crest factor (median)", v, f"≥ {t['crest_factor_median_db_min']} dB",
        v is not None and v >= t["crest_factor_median_db_min"], " dB")
    lo, hi = t["spectral_tilt_db_per_octave"]
    v = S["spectral_tilt_db_per_octave"]
    add("Spectral tilt", v, f"{lo} to {hi} dB/oct (flatter = brighter)", v is not None and lo <= v <= hi, " dB/oct")
    if not St.get("is_mono", True):
        v = St.get("phase_correlation_min_window")
        add("Worst phase correlation", v, f"≥ {t['phase_correlation_min']}",
            v is not None and v >= t["phase_correlation_min"])
    return rows

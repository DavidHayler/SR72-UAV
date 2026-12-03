"""Compare a mix against one or more reference tracks."""
from __future__ import annotations

import numpy as np


def compare(mix: dict, ref: dict) -> dict:
    """Differences mix - reference for the numbers that matter most.

    Band levels are compared as *share of energy* so a louder master doesn't
    look 'brighter' just because it's louder.
    """
    m, r = mix["summary"], ref["summary"]

    def d(a, b, n=1):
        return None if a is None or b is None else round(a - b, n)

    bands = {}
    for name, mb in m["spectrum"]["bands"].items():
        rb = r["spectrum"]["bands"][name]
        bands[name] = d(mb["level_db"], rb["level_db"])
    zones = {k: d(v, r["spectrum"]["focus_zones_db_rel"].get(k)) for k, v in m["spectrum"]["focus_zones_db_rel"].items()}

    ms, rs = m.get("stereo", {}), r.get("stereo", {})
    return {
        "reference": ref["name"],
        "loudness_diff_lu": d(m["loudness"]["integrated_lufs"], r["loudness"]["integrated_lufs"]),
        "plr_diff_db": d(m["loudness"]["plr_db"], r["loudness"]["plr_db"]),
        "lra_diff_lu": d(m["loudness"]["loudness_range_lu"], r["loudness"]["loudness_range_lu"]),
        "crest_diff_db": d(m["loudness"]["crest_factor_median_db"], r["loudness"]["crest_factor_median_db"]),
        "tilt_diff_db_per_oct": d(m["spectrum"]["spectral_tilt_db_per_octave"], r["spectrum"]["spectral_tilt_db_per_octave"], 2),
        "band_level_diff_db": bands,
        "focus_zone_diff_db": zones,
        "side_to_mid_diff_db": d(ms.get("side_to_mid_db"), rs.get("side_to_mid_db")),
        "correlation_diff": d(ms.get("phase_correlation_mean"), rs.get("phase_correlation_mean"), 2),
        "vocal_presence_diff_pct": d(m["vocals"]["presence_1k_4k_share_pct"], r["vocals"]["presence_1k_4k_share_pct"]),
        "note": "Positive = your mix has more of it than the reference.",
    }


def average_curve(curves: list[tuple[np.ndarray, np.ndarray]]):
    """Average several spectrum curves (same frequency grid) into one 'target' curve."""
    if not curves:
        return None
    n = min(len(c[0]) for c in curves)
    return curves[0][0][:n], np.mean([c[1][:n] for c in curves], axis=0)

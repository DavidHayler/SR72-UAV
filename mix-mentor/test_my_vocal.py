"""Test the pitch engine on one of your own vocal recordings.

Usage (from the mix-mentor folder, with the environment active):

    python test_my_vocal.py "C:\\path\\to\\Rainwater (Vocals).wav"
    python test_my_vocal.py vocals.wav --key A --scale minor --strength 0.6

It never changes your file. It writes, into a folder called pitch_test_output:
    <name>-tuned.wav        the corrected vocal
    <name>-AB.wav           A/B in one file: 8 s original, 8 s tuned, repeating
    <name>-report.txt       the summary below plus every note
    <name>-pitch.html       an interactive pitch chart (open it in your browser)
Then paste the printed summary back to Claude.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

from mixmentor.studio import pitch


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("vocal", help="a vocal stem (WAV/FLAC/MP3). Use an isolated vocal, not a full mix.")
    ap.add_argument("--key", choices=pitch.NOTE_NAMES, help="song key root, e.g. A (default: detect)")
    ap.add_argument("--scale", choices=["auto", "major", "minor", "chromatic"], default="auto")
    ap.add_argument("--strength", type=float, default=0.6, help="0-1, default 0.6")
    ap.add_argument("--instrumental", help="optional instrumental/bounce file for more reliable key detection")
    args = ap.parse_args()

    src = Path(args.vocal)
    if not src.exists():
        sys.exit(f"File not found: {src}")
    y, sr = sf.read(str(src), dtype="float32", always_2d=True)
    y = y.T
    settings = pitch.PitchSettings(key_root=pitch.NOTE_NAMES.index(args.key) if args.key else None,
                                   scale=args.scale if not (args.key and args.scale == "auto") else "major",
                                   strength=args.strength)
    hint = None
    if args.instrumental:
        yi, sri = sf.read(args.instrumental, dtype="float32", always_2d=True)
        hint = pitch.detect_key(yi.T, sri)

    print(f"Analysing {src.name} ({y.shape[1] / sr:.0f} s, {y.shape[0]} ch, {sr} Hz)…")
    t0 = time.time()
    pa = pitch.analyse_vocal(y, sr, settings, key_hint=hint,
                             progress=lambda p: print(f"\r  tracking pitch {p * 100:5.1f}%", end=""))
    t1 = time.time()
    print(f"\n  done in {t1 - t0:.1f} s. Rendering…")
    out = pitch.render_correction(y, sr, pa)
    t2 = time.time()

    # Check the result by re-analysing it.
    after = pitch.analyse_vocal(out, sr, settings, key_hint=(pa.key_root, pa.scale))
    s_before, s_after = pa.summary(), after.summary()
    vib_b = [n.vibrato_depth_cents for n in pa.notes if n.vibrato_depth_cents]
    vib_a = [n.vibrato_depth_cents for n in after.notes if n.vibrato_depth_cents]

    od = src.parent / "pitch_test_output"
    od.mkdir(exist_ok=True)
    stem = src.stem
    sf.write(str(od / f"{stem}-tuned.wav"), out.T, sr, subtype="FLOAT")
    seg = int(8 * sr)
    ab = []
    for i in range(0, y.shape[1], seg):
        ab += [y[:, i : i + seg], np.zeros((y.shape[0], int(0.3 * sr)), np.float32),
               out[:, i : i + seg], np.zeros((y.shape[0], int(0.6 * sr)), np.float32)]
    sf.write(str(od / f"{stem}-AB.wav"), np.concatenate(ab, axis=1).T, sr, subtype="FLOAT")

    lines = [
        "=== Pitch engine test ===",
        f"file: {src.name}  length: {y.shape[1] / sr:.0f}s  channels: {y.shape[0]}  rate: {sr}",
        f"key: {s_before['key']} ({s_before['key_source']})  strength: {settings.strength}",
        f"speed: analysis {t1 - t0:.1f}s, render {t2 - t1:.1f}s",
        f"notes found: {s_before['notes_found']}  voiced: {s_before['voiced_seconds']}s",
        f"median cents off: before {s_before['median_abs_cents_off']}  after {s_after['median_abs_cents_off']}",
        f"notes within 10c: before {s_before['pct_notes_within_10c']}%  after {s_after['pct_notes_within_10c']}%",
        f"notes within 25c: before {s_before['pct_notes_within_25c']}%  after {s_after['pct_notes_within_25c']}%",
        f"notes corrected: {s_before['notes_corrected']}  mean correction: {s_before['mean_correction_cents']}c",
        f"vibrato notes: before {len(vib_b)} (median {np.median(vib_b) if vib_b else 0:.0f}c)  "
        f"after {len(vib_a)} (median {np.median(vib_a) if vib_a else 0:.0f}c)",
        f"peak level: before {20 * np.log10(np.max(np.abs(y)) + 1e-9):.1f} dBFS  "
        f"after {20 * np.log10(np.max(np.abs(out)) + 1e-9):.1f} dBFS",
    ]
    summary = "\n".join(lines)
    note_lines = ["", "start  end    note  sung_off  correction  vibrato"] + [
        f"{r['start_s']:6.2f} {r['end_s']:6.2f}  {r['note']:4}  {r['sung_cents_off']:+7.1f}  "
        f"{r['correction_cents']:+9.1f}   {r['vibrato_depth_cents'] or '':>5}"
        for r in (n.as_row() for n in pa.notes)
    ]
    (od / f"{stem}-report.txt").write_text(summary + "\n" + "\n".join(note_lines) + "\n", encoding="utf-8")
    try:
        from mixmentor.charts import pitch_chart

        pitch_chart(pa).write_html(str(od / f"{stem}-pitch.html"))
    except Exception as e:  # chart is a nice-to-have
        print("  (chart not written:", e, ")")

    print("\n" + summary)
    print(f"\nFiles written to: {od}")
    print("Listen to the -AB.wav file (original, then tuned, every 8 seconds), then paste the summary above to Claude.")


if __name__ == "__main__":
    main()

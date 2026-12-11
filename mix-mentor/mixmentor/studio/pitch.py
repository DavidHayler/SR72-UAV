"""Vocal pitch analysis and gentle, natural pitch correction.

How it works, in plain terms:

1. TRACK   - follow the sung pitch every ~12 ms with librosa's pYIN tracker.
2. NOTES   - split the pitch line into notes. Each note gets a "centre" pitch taken from a
             slow, smoothed version of the line, so vibrato (the fast 4-7 Hz wobble) does not
             change where the note is judged to be.
3. TARGET  - pick the nearest note in the song's key for each note centre.
4. PLAN    - work out a correction for each note: only notes that are noticeably off
             (outside the dead band) get moved, only part of the way (strength), and very
             far-off notes are left alone because they are usually intentional (slides,
             blue notes). The whole note is moved as one, so the vibrato and expression
             inside it are kept exactly. Corrections fade in at the start of each note so
             natural scoops into notes survive.
5. RENDER  - shift the pitch with PSOLA (pitch-synchronous overlap-add), which moves pitch
             without moving the formants, so the voice keeps its character. Parts of the
             vocal that need no correction are passed through untouched.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

import librosa
import numpy as np
from scipy import signal

ANALYSIS_SR = 22050
HOP = 256  # 11.6 ms per pitch frame
FRAME = 1024  # 46 ms: short enough to follow vibrato faithfully
FRAME_RATE = ANALYSIS_SR / HOP

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
SCALES = {
    "major": [0, 2, 4, 5, 7, 9, 11],
    "minor": [0, 2, 3, 5, 7, 8, 10],
    "chromatic": list(range(12)),
}
_MAJOR_PROFILE = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
_MINOR_PROFILE = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])


def midi_name(m: float) -> str:
    m = int(round(m))
    return f"{NOTE_NAMES[m % 12]}{m // 12 - 1}"


@dataclass
class PitchSettings:
    key_root: int | None = None  # 0 = C ... 11 = B; None = detect automatically
    scale: str = "auto"  # "major", "minor", "chromatic" or "auto"
    strength: float = 0.6  # 0 = off, 1 = all the way to the target note
    deadband_cents: float = 12.0  # notes closer than this to the target are left alone
    max_correction_cents: float = 70.0  # notes further off are treated as intentional
    drift: float = 0.25  # 0..1: how much slow wander inside a note is straightened (vibrato is never touched)
    retune_ms: float = 70.0  # how gradually the correction fades in at each note start
    min_note_ms: float = 90.0  # shorter blips (passing tones, glides) are left alone
    fmin: float = 70.0
    fmax: float = 1000.0


@dataclass
class Note:
    start_s: float
    end_s: float
    centre_midi: float
    target_midi: int
    deviation_cents: float  # + = sharp, - = flat, compared with the target
    correction_cents: float  # what the engine applies to the note centre
    vibrato_rate_hz: float | None
    vibrato_depth_cents: float | None  # peak-to-peak
    i0: int = field(repr=False, default=0)
    i1: int = field(repr=False, default=0)

    def as_row(self) -> dict:
        return {
            "start_s": round(self.start_s, 2),
            "end_s": round(self.end_s, 2),
            "note": midi_name(self.target_midi),
            "sung_cents_off": round(self.deviation_cents, 1),
            "correction_cents": round(self.correction_cents, 1),
            "vibrato_hz": None if self.vibrato_rate_hz is None else round(self.vibrato_rate_hz, 1),
            "vibrato_depth_cents": None if self.vibrato_depth_cents is None else round(self.vibrato_depth_cents, 0),
        }


@dataclass
class PitchAnalysis:
    times: np.ndarray  # frame times (s)
    midi: np.ndarray  # tracked pitch in MIDI note numbers (NaN = unvoiced)
    slow_midi: np.ndarray  # pitch with vibrato smoothed out
    notes: list[Note]
    key_root: int
    scale: str
    key_source: str
    correction_cents: np.ndarray | None = None  # per-frame plan, filled by plan_correction

    def summary(self) -> dict:
        devs = np.array([abs(n.deviation_cents) for n in self.notes]) if self.notes else np.array([0.0])
        vib = [n.vibrato_depth_cents for n in self.notes if n.vibrato_depth_cents]
        corrected = [n for n in self.notes if abs(n.correction_cents) > 0.5]
        return {
            "key": f"{NOTE_NAMES[self.key_root]} {self.scale}",
            "key_source": self.key_source,
            "notes_found": len(self.notes),
            "voiced_seconds": round(float(np.sum(~np.isnan(self.midi))) / FRAME_RATE, 1),
            "median_abs_cents_off": round(float(np.median(devs)), 1),
            "pct_notes_within_10c": round(100 * float(np.mean(devs <= 10)), 1),
            "pct_notes_within_25c": round(100 * float(np.mean(devs <= 25)), 1),
            "notes_corrected": len(corrected),
            "mean_correction_cents": round(float(np.mean([abs(n.correction_cents) for n in corrected])), 1) if corrected else 0.0,
            "notes_with_vibrato": len(vib),
            "median_vibrato_depth_cents": round(float(np.median(vib)), 0) if vib else None,
        }


# ---------------------------------------------------------------- 1. tracking

def track_pitch(y: np.ndarray, sr: int, settings: PitchSettings, progress=None) -> np.ndarray:
    """Return per-frame pitch in MIDI numbers (NaN where nothing is sung)."""
    mono = librosa.to_mono(y) if y.ndim > 1 else y
    y22 = librosa.resample(mono, orig_sr=sr, target_sr=ANALYSIS_SR) if sr != ANALYSIS_SR else mono
    n_frames = 1 + len(y22) // HOP
    f0 = np.full(n_frames, np.nan)

    # Only run the (slow) tracker where there is actually singing.
    chunks = librosa.effects.split(y22, top_db=45, frame_length=FRAME, hop_length=HOP)
    total = sum(b - a for a, b in chunks) or 1
    done = 0
    for a, b in chunks:
        a0 = max(0, (a - FRAME) // HOP * HOP)
        b0 = min(len(y22), b + FRAME)
        seg = y22[a0:b0]
        if len(seg) < 2 * FRAME:
            continue
        f, voiced, _ = librosa.pyin(seg, fmin=settings.fmin, fmax=settings.fmax, sr=ANALYSIS_SR,
                                    frame_length=FRAME, hop_length=HOP)
        # pYIN decides *where* there is a pitch (robust), but reports it in 10-cent steps.
        # YIN with sub-sample interpolation gives the precise value; use it where both agree.
        fine = librosa.yin(seg, fmin=settings.fmin, fmax=settings.fmax, sr=ANALYSIS_SR,
                           frame_length=FRAME, hop_length=HOP)[: len(f)]
        agree = np.abs(12 * np.log2(np.maximum(fine, 1e-6) / np.where(voiced, f, 1.0))) < 0.5
        f = np.where(voiced, np.where(agree, fine, f), np.nan)
        i0 = a0 // HOP
        dst = f0[i0 : i0 + len(f)]
        src = f[: len(dst)]
        f0[i0 : i0 + len(dst)] = np.where(np.isnan(dst), src, dst)
        done += b - a
        if progress:
            progress(done / total)

    midi = librosa.hz_to_midi(f0)
    return _clean(midi)


def _clean(midi: np.ndarray) -> np.ndarray:
    """Remove octave glitches and fill tiny gaps."""
    m = midi.copy()
    filled = np.where(np.isnan(m), np.nanmedian(m) if np.any(~np.isnan(m)) else 60, m)
    med = signal.medfilt(filled, 7)
    m[np.abs(m - med) > 5] = np.nan  # single-frame jumps of > 5 semitones are tracker errors
    # Fill gaps of up to 3 frames inside a phrase.
    isn = np.isnan(m)
    idx = np.arange(len(m))
    runs = _runs(~isn)
    for (a1, b1), (a2, b2) in zip(runs[:-1], runs[1:]):
        if 0 < a2 - b1 <= 3:
            m[b1:a2] = np.interp(idx[b1:a2], [b1 - 1, a2], [m[b1 - 1], m[a2]])
    return m


def _runs(mask: np.ndarray) -> list[tuple[int, int]]:
    """Start/end (exclusive) index pairs of True runs."""
    d = np.diff(np.concatenate([[0], mask.astype(int), [0]]))
    return list(zip(np.where(d == 1)[0], np.where(d == -1)[0]))


# ---------------------------------------------------------------- 2. notes

def _slow_curve(midi: np.ndarray) -> np.ndarray:
    """Pitch with vibrato filtered out (low-pass ~3 Hz), per voiced run."""
    slow = np.full_like(midi, np.nan)
    sos = signal.butter(2, 3.0, fs=FRAME_RATE, output="sos")
    for a, b in _runs(~np.isnan(midi)):
        seg = midi[a:b]
        if b - a > 30:
            slow[a:b] = signal.sosfiltfilt(sos, seg)
        else:
            slow[a:b] = np.median(seg)
    return slow


def _segment_notes(slow: np.ndarray, min_frames: int) -> list[tuple[int, int]]:
    """Split voiced runs into notes using hysteresis on the smoothed pitch."""
    notes = []
    confirm = 4  # frames a new pitch must hold before we call it a new note
    for a, b in _runs(~np.isnan(slow)):
        start, cur = a, round(slow[a])
        streak_start, streak = None, 0
        for i in range(a, b):
            if abs(slow[i] - cur) > 0.7:
                if streak == 0:
                    streak_start = i
                streak += 1
                if streak >= confirm:
                    notes.append((start, streak_start))
                    start, cur, streak = streak_start, round(slow[i]), 0
            else:
                streak = 0
        notes.append((start, b))
    out = []
    for s, e in notes:
        if e - s < min_frames:
            continue
        # A short segment whose pitch keeps moving is a slide between notes, not a note.
        if e - s < 0.2 * FRAME_RATE and abs(slow[e - 1] - slow[s]) > 0.5:
            continue
        out.append((s, e))
    return out


def _vibrato(resid_cents: np.ndarray, dur_s: float) -> tuple[float | None, float | None]:
    if dur_s < 0.3 or resid_cents.size < 10:
        return None, None
    depth = float(np.percentile(resid_cents, 95) - np.percentile(resid_cents, 5))  # ~peak-to-peak
    if depth < 15:
        return None, None
    crossings = np.sum(np.diff(np.sign(resid_cents - np.mean(resid_cents))) != 0)
    rate = crossings / 2 / dur_s
    if not 3.0 <= rate <= 9.0:
        return None, depth
    return float(rate), depth


# ---------------------------------------------------------------- 3. key

def detect_key(chroma_source: np.ndarray, sr: int) -> tuple[int, str]:
    """Key from an instrumental mix or bounce (more reliable than the vocal alone)."""
    mono = librosa.to_mono(chroma_source) if chroma_source.ndim > 1 else chroma_source
    y22 = librosa.resample(mono, orig_sr=sr, target_sr=ANALYSIS_SR)
    chroma = librosa.feature.chroma_cqt(y=librosa.effects.harmonic(y22), sr=ANALYSIS_SR).mean(axis=1)
    best, best_r = (0, "major"), -2.0
    for root in range(12):
        for name, prof in (("major", _MAJOR_PROFILE), ("minor", _MINOR_PROFILE)):
            r = np.corrcoef(chroma, np.roll(prof, root))[0, 1]
            if r > best_r:
                best, best_r = (root, name), r
    return best


def _key_from_notes(midi: np.ndarray) -> tuple[int, str]:
    v = midi[~np.isnan(midi)]
    hist = np.bincount(np.round(v).astype(int) % 12, minlength=12).astype(float)
    best, best_r = (0, "major"), -2.0
    for root in range(12):
        for name, prof in (("major", _MAJOR_PROFILE), ("minor", _MINOR_PROFILE)):
            r = np.corrcoef(hist, np.roll(prof, root))[0, 1]
            if r > best_r:
                best, best_r = (root, name), r
    return best


def _nearest_in_scale(centre: float, root: int, scale: str) -> int:
    pcs = {(root + i) % 12 for i in SCALES[scale]}
    cands = [m for m in range(int(np.floor(centre)) - 2, int(np.ceil(centre)) + 3) if m % 12 in pcs]
    return min(cands, key=lambda m: abs(m - centre))


# ---------------------------------------------------------------- public: analyse + plan

def analyse_vocal(y: np.ndarray, sr: int, settings: PitchSettings, key_hint: tuple[int, str] | None = None,
                  progress=None) -> PitchAnalysis:
    midi = track_pitch(y, sr, settings, progress)
    slow = _slow_curve(midi)
    times = np.arange(len(midi)) / FRAME_RATE

    notes = []
    min_frames = int(settings.min_note_ms / 1000 * FRAME_RATE)
    for i0, i1 in _segment_notes(slow, min_frames):
        edge = min((i1 - i0) // 4, 6)  # ignore the glide in/out when judging the note
        core = slice(i0 + edge, i1 - edge)
        centre = float(np.median(slow[core]))
        core_dur = (core.stop - core.start) / FRAME_RATE
        rate, depth = _vibrato((midi[core] - slow[core]) * 100, core_dur)
        notes.append(Note(times[i0], times[i1 - 1], centre, int(round(centre)), 0.0, 0.0, rate, depth, i0, i1))

    pa = PitchAnalysis(times, midi, slow, notes, 0, "chromatic", "")
    assign_key(pa, settings, key_hint)
    plan_correction(pa, settings)
    return pa


def assign_key(pa: PitchAnalysis, settings: PitchSettings, key_hint: tuple[int, str] | None = None) -> None:
    """Choose the key/scale and give every note its target. Cheap: no re-tracking."""
    if settings.key_root is not None and settings.scale in SCALES:
        root, scale, source = settings.key_root, settings.scale, "set by you"
    elif key_hint is not None:
        root, scale, source = key_hint[0], key_hint[1], "detected from the instrumental stems"
    else:
        root, scale = _key_from_notes(pa.midi)
        source = "detected from the vocal"
    if settings.scale in SCALES and settings.key_root is None:
        scale = settings.scale
        source += " (scale set by you)"
    pa.key_root, pa.scale, pa.key_source = root, scale, source
    for n in pa.notes:
        n.target_midi = _nearest_in_scale(n.centre_midi, root, scale)
        n.deviation_cents = (n.centre_midi - n.target_midi) * 100


def plan_correction(pa: PitchAnalysis, settings: PitchSettings) -> np.ndarray:
    """Per-frame correction in cents. Moves whole notes, so vibrato stays intact."""
    c = np.zeros(len(pa.midi))
    ramp_in = max(1, int(settings.retune_ms / 1000 * FRAME_RATE))
    ramp_out = max(1, int(0.03 * FRAME_RATE))
    for n in pa.notes:
        dev = -n.deviation_cents  # cents needed to land on target
        n.correction_cents = 0.0
        if abs(dev) > settings.max_correction_cents:
            continue  # probably intentional - leave it
        seg = np.zeros(n.i1 - n.i0)
        if abs(dev) > settings.deadband_cents:
            n.correction_cents = settings.strength * dev
            seg += n.correction_cents
        if settings.drift > 0:
            centre = n.centre_midi
            seg += settings.strength * settings.drift * (centre - pa.slow_midi[n.i0 : n.i1]) * 100
        seg = np.clip(seg, -settings.max_correction_cents, settings.max_correction_cents)
        env = np.ones_like(seg)
        k_in, k_out = min(ramp_in, len(seg) // 2), min(ramp_out, len(seg) // 2)
        if k_in:
            env[:k_in] = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, k_in))
        if k_out:
            env[-k_out:] = np.minimum(env[-k_out:], 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, k_out)))
        c[n.i0 : n.i1] = seg * env
    c = np.convolve(c, np.ones(5) / 5, mode="same")  # no steps anywhere
    pa.correction_cents = c
    return c


# ---------------------------------------------------------------- 5. render (PSOLA)

_HANN_CACHE: dict[int, np.ndarray] = {}


def _hann(n: int) -> np.ndarray:
    w = _HANN_CACHE.get(n)
    if w is None:
        w = np.hanning(n + 2)[1:-1]
        _HANN_CACHE[n] = w
    return w


def _pitch_marks(mono: np.ndarray, sr: int, f0_samples: np.ndarray) -> np.ndarray:
    """One mark per glottal period in voiced parts (placed on waveform peaks), every 10 ms elsewhere."""
    sos = signal.butter(4, 1000, fs=sr, output="sos")
    lp = signal.sosfiltfilt(sos, mono)
    n = len(mono)
    step_unvoiced = int(sr * 0.01)
    marks = []
    t = 0
    prev_voiced = False
    while t < n:
        f = f0_samples[t]
        if np.isnan(f):
            marks.append(t)
            t += step_unvoiced
            prev_voiced = False
            continue
        period = sr / f
        if prev_voiced:
            lo, hi = int(t + 0.8 * period), int(t + 1.2 * period)
        else:
            lo, hi = t, int(t + period)
        hi = min(hi, n)
        if lo >= hi:
            break
        m = lo + int(np.argmax(lp[lo:hi]))
        marks.append(m)
        t = m
        prev_voiced = True
    marks = np.unique(np.array(marks, dtype=int))
    return marks[marks < n]


def render_correction(y: np.ndarray, sr: int, pa: PitchAnalysis) -> np.ndarray:
    """Apply pa.correction_cents to audio y (channels x samples or 1-D). Same length as input."""
    x = y[np.newaxis, :] if y.ndim == 1 else y
    n = x.shape[1]
    frame_t = pa.times
    sample_t = np.arange(n) / sr
    cents = np.interp(sample_t, frame_t, pa.correction_cents, left=0, right=0)
    if np.max(np.abs(cents)) < 0.5:
        return y.copy()

    # Per-sample f0 (Hz), NaN when unvoiced.
    hz = librosa.midi_to_hz(np.where(np.isnan(pa.midi), 0, pa.midi))
    f0s = np.interp(sample_t, frame_t, hz)
    voiced = np.interp(sample_t, frame_t, (~np.isnan(pa.midi)).astype(float)) > 0.5
    f0s = np.where(voiced, f0s, np.nan)
    ratio = 2 ** (cents / 1200)

    mono = x.mean(axis=0)
    marks = _pitch_marks(mono, sr, f0s)
    periods = np.diff(np.append(marks, n)).clip(16, int(sr / 50))

    out = np.zeros_like(x)
    wsum = np.zeros(n)
    ts = float(marks[0])
    k = 0
    while ts < n:
        t_int = int(ts)
        # nearest analysis mark to this synthesis position
        while k + 1 < len(marks) and abs(marks[k + 1] - ts) <= abs(marks[k] - ts):
            k += 1
        ta, p = marks[k], int(periods[k])
        a0, a1 = max(0, ta - p), min(n, ta + p + 1)
        w = _hann(2 * p + 1)[a0 - (ta - p) : (2 * p + 1) - ((ta + p + 1) - a1)]
        s0 = t_int - (ta - a0)
        s1 = s0 + (a1 - a0)
        c0, c1 = max(0, s0), min(n, s1)
        if c1 > c0:
            ws = w[c0 - s0 : c1 - s0]
            out[:, c0:c1] += x[:, a0 + (c0 - s0) : a0 + (c1 - s0)] * ws
            wsum[c0:c1] += ws
        ts += p / ratio[min(t_int, n - 1)]

    good = wsum > 1e-3
    out[:, good] /= wsum[good]
    out[:, ~good] = x[:, ~good]

    # Pass untouched audio straight through: blend only where a correction is applied.
    mask = (np.abs(cents) > 0.5).astype(float)
    fade = int(0.02 * sr)
    mask = np.convolve(mask, np.ones(fade) / fade, mode="same").clip(0, 1)
    res = x * (1 - mask) + out * mask
    return res[0] if y.ndim == 1 else res


def correct_vocal(y: np.ndarray, sr: int, settings: PitchSettings, key_hint=None, progress=None):
    """Convenience: analyse + plan + render. Returns (corrected_audio, analysis)."""
    pa = analyse_vocal(y, sr, settings, key_hint=key_hint, progress=progress)
    return render_correction(y, sr, pa), pa


def settings_dict(s: PitchSettings) -> dict:
    return asdict(s)

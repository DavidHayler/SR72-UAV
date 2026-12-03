"""Audio analysis: loudness, dynamics, spectrum, stereo, tempo/key, structure, vocals.

Everything here is plain measurement - no AI. The numbers are handed to Claude
afterwards so it can reason about them like an engineer reading meters.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import librosa
import numpy as np
import pyloudnorm as pyln
from scipy import signal

try:  # Essentia is optional: it is hard to install on Windows.
    import essentia.standard as es  # type: ignore

    HAS_ESSENTIA = True
except Exception:  # pragma: no cover - depends on the user's machine
    HAS_ESSENTIA = False

SR = 44100

# Frequency bands used in the report (Hz).
BANDS = {
    "sub": (20, 60),
    "low": (60, 250),
    "low_mids": (250, 500),
    "mids": (500, 2000),
    "high_mids": (2000, 6000),
    "air": (6000, 20000),
}

# Narrower "problem zones" that matter for acoustic recordings.
FOCUS_ZONES = {
    "boom_mud_100_250": (100, 250),
    "boxiness_300_600": (300, 600),
    "harshness_2k_5k": (2000, 5000),
    "sibilance_5k_9k": (5000, 9000),
}

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
# Krumhansl-Schmuckler key profiles.
_MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
_MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])


def _db(x: float, floor: float = -120.0) -> float:
    return float(max(20 * math.log10(max(x, 1e-12)), floor))


def _r(x, n=2):
    """Round for JSON; keeps None/NaN-safe."""
    if x is None:
        return None
    try:
        if not np.isfinite(x):
            return None
    except TypeError:
        return x
    return round(float(x), n)


@dataclass
class TrackAnalysis:
    name: str
    duration_s: float
    sample_rate: int
    channels: int
    summary: dict = field(default_factory=dict)  # compact numbers for Claude + history
    curves: dict = field(default_factory=dict)  # arrays for charts (not sent to Claude)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "duration_s": self.duration_s,
            "sample_rate": self.sample_rate,
            "channels": self.channels,
            "summary": self.summary,
        }


# ---------------------------------------------------------------- loading

def load_audio(path: str) -> tuple[np.ndarray, int]:
    """Return audio as float32 array shaped (channels, samples) at 44.1 kHz."""
    y, sr = librosa.load(path, sr=SR, mono=False)
    if y.ndim == 1:
        y = y[np.newaxis, :]
    return y.astype(np.float32), sr


# ---------------------------------------------------------------- loudness & dynamics

def _true_peak_dbtp(y: np.ndarray) -> float:
    """Approximate true peak via 4x oversampling (as in ITU-R BS.1770)."""
    peaks = []
    for ch in y:
        up = signal.resample_poly(ch, 4, 1)
        peaks.append(np.max(np.abs(up)))
    return _db(max(peaks))


def _short_term_loudness(y: np.ndarray, sr: int, win_s=3.0, hop_s=1.0):
    meter = pyln.Meter(sr, block_size=0.4)
    win, hop = int(win_s * sr), int(hop_s * sr)
    times, values = [], []
    data = y.T
    if data.shape[0] < win:
        return np.array([0.0]), np.array([meter.integrated_loudness(data)])
    for start in range(0, data.shape[0] - win + 1, hop):
        seg = data[start : start + win]
        with np.errstate(divide="ignore"):
            v = meter.integrated_loudness(seg)
        times.append((start + win / 2) / sr)
        values.append(v if np.isfinite(v) else -70.0)
    return np.array(times), np.array(values)


def _loudness_range(st_values: np.ndarray) -> float:
    """EBU R128-style LRA from short-term loudness (abs gate -70, rel gate -20)."""
    v = st_values[st_values > -70]
    if v.size < 3:
        return 0.0
    rel_gate = 10 * np.log10(np.mean(10 ** (v / 10))) - 20
    v = v[v > rel_gate]
    if v.size < 3:
        return 0.0
    return float(np.percentile(v, 95) - np.percentile(v, 10))


def loudness_and_dynamics(y: np.ndarray, sr: int) -> tuple[dict, dict]:
    meter = pyln.Meter(sr)
    integrated = meter.integrated_loudness(y.T)
    true_peak = _true_peak_dbtp(y)
    sample_peak = _db(float(np.max(np.abs(y))))
    mono = y.mean(axis=0)
    rms_db = _db(float(np.sqrt(np.mean(mono**2))))
    st_t, st_v = _short_term_loudness(y, sr)
    lra = _loudness_range(st_v)

    # Crest factor per 1s window: low, uniform values = squashed transients.
    win = sr
    crest = []
    for s in range(0, len(mono) - win + 1, win):
        seg = mono[s : s + win]
        r = np.sqrt(np.mean(seg**2))
        if r > 1e-4:
            crest.append(_db(np.max(np.abs(seg))) - _db(r))
    crest = np.array(crest) if crest else np.array([0.0])

    summary = {
        "integrated_lufs": _r(integrated, 1),
        "true_peak_dbtp": _r(true_peak, 2),
        "sample_peak_dbfs": _r(sample_peak, 2),
        "rms_dbfs": _r(rms_db, 1),
        "plr_db": _r(true_peak - integrated, 1),  # peak-to-loudness ratio
        "loudness_range_lu": _r(lra, 1),
        "crest_factor_median_db": _r(float(np.median(crest)), 1),
        "crest_factor_p10_db": _r(float(np.percentile(crest, 10)), 1),
        "short_term_lufs_max": _r(float(np.max(st_v)), 1),
        "short_term_lufs_min_active": _r(float(np.min(st_v[st_v > -60])) if np.any(st_v > -60) else None, 1),
        "clipping_risk": bool(true_peak > -1.0),
    }
    return summary, {"st_times": st_t, "st_lufs": st_v}


# ---------------------------------------------------------------- spectrum

def spectrum(y: np.ndarray, sr: int) -> tuple[dict, dict]:
    mono = y.mean(axis=0)
    freqs, psd = signal.welch(mono, fs=sr, nperseg=8192, noverlap=4096)
    total = np.sum(psd[(freqs >= 20) & (freqs <= 20000)]) + 1e-20

    def band_share(lo, hi):
        m = (freqs >= lo) & (freqs < hi)
        return float(np.sum(psd[m]) / total)

    bands = {}
    for name, (lo, hi) in BANDS.items():
        share = band_share(lo, hi)
        bands[name] = {"range_hz": [lo, hi], "energy_pct": _r(100 * share, 1), "level_db": _r(_db(share) / 2, 1)}

    # Zones are reported relative to the average density of the 200Hz-8kHz region, in dB,
    # normalised per Hz so wide and narrow zones are comparable.
    ref_mask = (freqs >= 200) & (freqs <= 8000)
    ref_density = np.mean(psd[ref_mask]) + 1e-20
    zones = {}
    for name, (lo, hi) in FOCUS_ZONES.items():
        m = (freqs >= lo) & (freqs < hi)
        zones[name] = _r(10 * np.log10(np.mean(psd[m]) / ref_density + 1e-20), 1)

    # Tilt: slope of the spectrum in dB/octave between 100 Hz and 10 kHz.
    # Natural acoustic mixes typically sit around -3 to -5 dB/oct (pink-ish);
    # flatter (closer to 0) reads bright/"glossy".
    m = (freqs >= 100) & (freqs <= 10000)
    slope = np.polyfit(np.log2(freqs[m]), 10 * np.log10(psd[m] + 1e-20), 1)[0]

    centroid = float(np.mean(librosa.feature.spectral_centroid(y=mono, sr=sr)))
    rolloff = float(np.mean(librosa.feature.spectral_rolloff(y=mono, sr=sr, roll_percent=0.95)))

    # Smoothed curve for charting (1/6-octave).
    curve_f, curve_db = _smooth_octave(freqs, psd, fraction=6)

    summary = {
        "bands": bands,
        "focus_zones_db_rel": zones,
        "spectral_tilt_db_per_octave": _r(slope, 2),
        "spectral_centroid_hz": _r(centroid, 0),
        "rolloff_95_hz": _r(rolloff, 0),
    }
    return summary, {"spec_freqs": curve_f, "spec_db": curve_db}


def _smooth_octave(freqs, psd, fraction=6):
    centers = 20 * 2 ** (np.arange(0, 10 * fraction + 1) / fraction)
    centers = centers[centers <= 20000]
    out_f, out_db = [], []
    half = 2 ** (1 / (2 * fraction))
    for c in centers:
        m = (freqs >= c / half) & (freqs < c * half)
        if np.any(m):
            out_f.append(c)
            out_db.append(10 * np.log10(np.mean(psd[m]) + 1e-20))
    out_db = np.array(out_db)
    out_db -= out_db.max()  # 0 dB = loudest region; makes tracks comparable
    return np.array(out_f), out_db


# ---------------------------------------------------------------- stereo

def stereo(y: np.ndarray, sr: int) -> tuple[dict, dict]:
    if y.shape[0] < 2:
        return {"is_mono": True}, {}
    L, R = y[0], y[1]
    mid, side = (L + R) / 2, (L - R) / 2

    def corr(a, b):
        d = np.sqrt(np.sum(a * a) * np.sum(b * b))
        return float(np.sum(a * b) / d) if d > 0 else 1.0

    overall = corr(L, R)
    win = int(0.5 * sr)
    t, c = [], []
    for s in range(0, len(L) - win + 1, win):
        if np.max(np.abs(L[s : s + win])) > 1e-3:
            t.append((s + win / 2) / sr)
            c.append(corr(L[s : s + win], R[s : s + win]))
    c = np.array(c) if c else np.array([overall])

    side_mid_db = _db(np.sqrt(np.mean(side**2))) - _db(np.sqrt(np.mean(mid**2)))

    # Width per band: how much side content lives in each band.
    def band_width(lo, hi):
        sos = signal.butter(4, [max(lo, 20), min(hi, sr / 2 - 1)], btype="band", fs=sr, output="sos")
        m_b, s_b = signal.sosfilt(sos, mid), signal.sosfilt(sos, side)
        return _r(_db(np.sqrt(np.mean(s_b**2))) - _db(np.sqrt(np.mean(m_b**2))), 1)

    per_band = {name: band_width(lo, hi) for name, (lo, hi) in BANDS.items()}

    meter = pyln.Meter(sr)
    stereo_lufs = meter.integrated_loudness(y.T)
    mono_lufs = meter.integrated_loudness(np.stack([mid, mid]).T)

    summary = {
        "is_mono": bool(np.allclose(L, R, atol=1e-4)),
        "phase_correlation_mean": _r(overall, 2),
        "phase_correlation_min_window": _r(float(np.min(c)), 2),
        "pct_time_negative_correlation": _r(100 * float(np.mean(c < 0)), 1),
        "side_to_mid_db": _r(side_mid_db, 1),
        "width_by_band_side_to_mid_db": per_band,
        "mono_fold_down_loss_lu": _r(stereo_lufs - mono_lufs, 1),
        "lr_balance_db": _r(_db(np.sqrt(np.mean(L**2))) - _db(np.sqrt(np.mean(R**2))), 1),
    }
    return summary, {"corr_times": np.array(t), "corr_values": c}


# ---------------------------------------------------------------- tempo, key, structure

def _estimate_key(chroma: np.ndarray) -> tuple[str, float]:
    prof = chroma.mean(axis=1)
    best, best_r = "C major", -2.0
    for i in range(12):
        for mode, tmpl in (("major", _MAJOR), ("minor", _MINOR)):
            r = np.corrcoef(prof, np.roll(tmpl, i))[0, 1]
            if r > best_r:
                best, best_r = f"{NOTE_NAMES[i]} {mode}", r
    return best, float(best_r)


def musical(y: np.ndarray, sr: int) -> tuple[dict, dict]:
    mono = librosa.to_mono(y)
    y22 = librosa.resample(mono, orig_sr=sr, target_sr=22050)
    sr22 = 22050
    y_harm, y_perc = librosa.effects.hpss(y22)

    tempo, beats = librosa.beat.beat_track(y=y_perc, sr=sr22)
    tempo = float(np.atleast_1d(tempo)[0])
    beat_times = librosa.frames_to_time(beats, sr=sr22)
    # Tempo stability: spread of inter-beat intervals (live/unclicked playing drifts - that's fine).
    ibi = np.diff(beat_times)
    tempo_drift_pct = float(np.std(ibi) / np.mean(ibi) * 100) if ibi.size > 4 else None

    chroma = librosa.feature.chroma_cqt(y=y_harm, sr=sr22)
    key, key_conf = _estimate_key(chroma)

    summary = {
        "tempo_bpm": _r(tempo, 1),
        "tempo_variation_pct": _r(tempo_drift_pct, 1),
        "key": key,
        "key_confidence": _r(key_conf, 2),
        "key_method": "librosa chroma + Krumhansl profiles",
    }

    if HAS_ESSENTIA:
        try:
            audio = mono.astype(np.float32)
            k, scale, strength = es.KeyExtractor(sampleRate=sr)(audio)
            bpm, *_ = es.RhythmExtractor2013(method="multifeature")(
                librosa.resample(mono, orig_sr=sr, target_sr=44100).astype(np.float32)
            )
            dyn_complexity, _ = es.DynamicComplexity(sampleRate=sr)(audio)
            summary.update(
                {
                    "key_essentia": f"{k} {scale}",
                    "key_essentia_strength": _r(strength, 2),
                    "tempo_bpm_essentia": _r(bpm, 1),
                    "dynamic_complexity_essentia": _r(dyn_complexity, 2),
                }
            )
        except Exception as e:  # never let optional analysis break the app
            summary["essentia_error"] = str(e)

    sections = _sections(y22, sr22, chroma, y)
    summary["sections"] = sections
    return summary, {"sections": sections}


def _sections(y22, sr22, chroma, y_full) -> list[dict]:
    """Rough section boundaries + similarity labels (A, B, C...)."""
    duration = len(y22) / sr22
    hop = 512
    mfcc = librosa.feature.mfcc(y=y22, sr=sr22, n_mfcc=13, hop_length=hop)
    n = min(chroma.shape[1], mfcc.shape[1])
    feats = np.vstack([librosa.util.normalize(chroma[:, :n], axis=1), librosa.util.normalize(mfcc[:, :n], axis=1)])
    # Smooth over ~2 seconds so we find sections, not notes.
    feats = librosa.util.sync(feats, np.arange(0, n, int(2 * sr22 / hop)), aggregate=np.median)
    k = int(np.clip(round(duration / 25), 2, 10))
    k = min(k, feats.shape[1] - 1) if feats.shape[1] > 2 else 1
    if k < 2:
        return [{"label": "A", "start_s": 0.0, "end_s": _r(duration, 1)}]
    bounds_idx = librosa.segment.agglomerative(feats, k)
    seg_frames = int(2 * sr22 / hop)
    bounds = sorted(set([0.0] + [float(b * seg_frames * hop / sr22) for b in bounds_idx] + [duration]))

    meter = pyln.Meter(SR)
    out, vecs, labels = [], [], []
    for a, b in zip(bounds[:-1], bounds[1:]):
        if b - a < 1.0:
            continue
        ia, ib = int(a * sr22 / hop / seg_frames), max(int(b * sr22 / hop / seg_frames), int(a * sr22 / hop / seg_frames) + 1)
        v = feats[:, ia:ib].mean(axis=1)
        # Label by similarity to earlier sections.
        label = None
        for prev_v, prev_l in zip(vecs, labels):
            cos = float(np.dot(v, prev_v) / (np.linalg.norm(v) * np.linalg.norm(prev_v) + 1e-9))
            if cos > 0.97:
                label = prev_l
                break
        if label is None:
            label = chr(ord("A") + len(set(labels)))
        vecs.append(v)
        labels.append(label)
        seg = y_full[:, int(a * SR) : int(b * SR)].T
        lufs = meter.integrated_loudness(seg) if seg.shape[0] > SR * 0.5 else float("nan")
        out.append({"label": label, "start_s": _r(a, 1), "end_s": _r(b, 1), "lufs": _r(lufs, 1)})
    return out


# ---------------------------------------------------------------- vocals

def vocals(y: np.ndarray, sr: int) -> dict:
    """Heuristic vocal checks on a full mix. These are estimates, not stem analysis."""
    mono = librosa.to_mono(y)
    y22 = librosa.resample(mono, orig_sr=sr, target_sr=22050)
    sr22 = 22050
    S = np.abs(librosa.stft(y22, n_fft=2048, hop_length=512)) ** 2
    f = librosa.fft_frequencies(sr=sr22, n_fft=2048)

    def band(lo, hi):
        return S[(f >= lo) & (f < hi)].sum(axis=0) + 1e-12

    total = S.sum(axis=0) + 1e-12
    active = total > np.percentile(total, 20)

    # Presence: proportion of energy in the core vocal intelligibility region (1-4 kHz).
    presence = band(1000, 4000) / total
    # Sibilance: 5-9 kHz bursts compared with the 1-4 kHz body, frame by frame.
    sib_ratio_db = 10 * np.log10(band(5000, 9000) / band(1000, 4000))
    sib_thresh = np.median(sib_ratio_db[active]) + 6
    sib_events = (sib_ratio_db > sib_thresh) & active
    # Harshness: 2-5 kHz vs 500 Hz-2 kHz.
    harsh_db = 10 * np.log10(band(2000, 5000) / band(500, 2000))

    # Pitch-correction heuristic on the predominant melody (middle 60 s to keep it quick).
    dur = len(y22) / sr22
    start = max(0.0, dur / 2 - 30)
    clip = y22[int(start * sr22) : int((start + 60) * sr22)]
    harm = librosa.effects.harmonic(clip)
    f0, voiced, _ = librosa.pyin(harm, fmin=80, fmax=900, sr=sr22, frame_length=2048, hop_length=512)
    pitch = {}
    if voiced is not None and np.sum(voiced) > 50:
        midi = librosa.hz_to_midi(f0[voiced])
        cents_off = (midi - np.round(midi)) * 100
        # Within-note wobble: natural singing drifts and has vibrato; hard-tuned vocals sit dead flat.
        d = np.abs(np.diff(midi)) * 100
        steady = d[d < 50]
        # Fast note-to-note jumps (>80 cents within one 23 ms hop) are a "T-Pain"/hard-tune signature.
        snap_rate = float(np.mean(d > 80))
        pitch = {
            "voiced_frames_analysed": int(np.sum(voiced)),
            "pct_within_10_cents_of_semitone": _r(100 * float(np.mean(np.abs(cents_off) < 10)), 1),
            "median_abs_cents_off_grid": _r(float(np.median(np.abs(cents_off))), 1),
            "within_note_movement_cents_per_frame": _r(float(np.median(steady)) if steady.size else None, 2),
            "hard_snap_rate_pct": _r(100 * snap_rate, 2),
        }
        # Natural singing: ~20-30% within 10 cents (uniform would be 20%), median ~20-25c.
        # Heavily tuned: >45% within 10 cents and very little within-note movement.
        score = 0
        if pitch["pct_within_10_cents_of_semitone"] and pitch["pct_within_10_cents_of_semitone"] > 40:
            score += 1
        if pitch["pct_within_10_cents_of_semitone"] and pitch["pct_within_10_cents_of_semitone"] > 50:
            score += 1
        if pitch["within_note_movement_cents_per_frame"] is not None and pitch["within_note_movement_cents_per_frame"] < 1.5:
            score += 1
        pitch["pitch_correction_suspicion"] = ["low", "possible", "likely", "strong"][score]
        pitch["note"] = "Estimated from the full mix's predominant pitch; instruments can skew it."

    return {
        "presence_1k_4k_share_pct": _r(100 * float(np.median(presence[active])), 1),
        # Count each burst once (rising edges), per minute of audio.
        "sibilance_events_per_min": _r(float(np.sum(np.diff(sib_events.astype(int)) == 1)) / max(dur / 60, 1e-6), 1),
        "sibilance_peak_ratio_db": _r(float(np.percentile(sib_ratio_db[active], 98)), 1),
        "harshness_2k5k_vs_500_2k_db_median": _r(float(np.median(harsh_db[active])), 1),
        "harshness_2k5k_vs_500_2k_db_p95": _r(float(np.percentile(harsh_db[active], 95)), 1),
        "pitch": pitch,
        "caveat": "Heuristic estimates from the full mix (no stem separation).",
    }


# ---------------------------------------------------------------- top level

def analyse_file(path: str, name: str, progress=None) -> TrackAnalysis:
    def step(msg):
        if progress:
            progress(msg)

    step("Loading audio")
    y, sr = load_audio(path)
    ta = TrackAnalysis(name=name, duration_s=round(y.shape[1] / sr, 1), sample_rate=sr, channels=y.shape[0])

    step("Measuring loudness and dynamics")
    s, c = loudness_and_dynamics(y, sr)
    ta.summary["loudness"] = s
    ta.curves.update(c)

    step("Measuring frequency balance")
    s, c = spectrum(y, sr)
    ta.summary["spectrum"] = s
    ta.curves.update(c)

    step("Measuring stereo image")
    s, c = stereo(y, sr)
    ta.summary["stereo"] = s
    ta.curves.update(c)

    step("Detecting tempo, key and sections")
    s, c = musical(y, sr)
    ta.summary["musical"] = s
    ta.curves.update(c)

    step("Checking vocals (presence, sibilance, tuning)")
    ta.summary["vocals"] = vocals(y, sr)
    ta.summary["essentia_available"] = HAS_ESSENTIA
    return ta

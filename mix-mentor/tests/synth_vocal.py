"""A synthetic 'singer' with known pitch errors, vibrato and slides, for testing."""
import numpy as np

SR = 44100

# (midi target, cents off, seconds, vibrato peak-to-peak cents, gap after (s), glide into next)
PHRASE = [
    (60, +35, 1.0, 0, 0.15, False),   # C4 sharp
    (62, -28, 0.8, 0, 0.0, True),     # D4 flat, slides into the next note
    (64, +6, 0.7, 0, 0.15, False),    # E4 nearly in tune -> should be left alone
    (67, -40, 1.4, 70, 0.15, False),  # G4 flat with wide vibrato -> fix centre, keep vibrato
    (69, +22, 0.9, 40, 0.15, False),  # A4 sharp with light vibrato
    (66, 0, 0.6, 0, 0.2, False),      # F#4: out of key (C major), 100c from F/G -> intentional, left alone
]


def make_vocal(phrase=PHRASE, sr=SR, seed=0):
    rng = np.random.default_rng(seed)
    f_cents, amp = [], []
    for i, (m, off, dur, vib, gap, glide) in enumerate(phrase):
        n = int(dur * sr)
        t = np.arange(n) / sr
        c = (m * 100 + off) + (vib / 2) * np.sin(2 * np.pi * 5.5 * t) * np.clip(t / 0.3, 0, 1)
        if glide and i + 1 < len(phrase):
            nxt = phrase[i + 1][0] * 100 + phrase[i + 1][1]
            g = int(0.08 * sr)
            c[-g:] = np.linspace(c[-g], nxt, g)
        env = np.minimum(1, np.minimum(t / 0.03, (dur - t) / 0.05))
        f_cents.append(c)
        amp.append(env)
        if gap:
            f_cents.append(np.full(int(gap * sr), c[-1]))
            amp.append(np.zeros(int(gap * sr)))
    cents = np.concatenate(f_cents)
    a = np.concatenate(amp)
    f0 = 440 * 2 ** ((cents / 100 - 69) / 12)
    phase = 2 * np.pi * np.cumsum(f0) / sr
    y = np.zeros_like(f0)
    formants = [(700, 120), (1150, 150), (2700, 250)]
    for h in range(1, 40):
        fh = h * f0
        env = sum(np.exp(-0.5 * ((fh - fc) / bw) ** 2) for fc, bw in formants) + 0.05
        y += np.where(fh < sr / 2 - 1000, env / h, 0) * np.sin(h * phase)
    y = 0.3 * y / np.max(np.abs(y)) * a + 0.002 * rng.normal(size=len(y))
    return y.astype(np.float32), sr

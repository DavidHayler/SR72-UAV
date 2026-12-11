"""Run with:  python -m pytest tests -q"""
import numpy as np
import pytest

from mixmentor.studio.pitch import PitchSettings, analyse_vocal, correct_vocal
from tests.synth_vocal import PHRASE, make_vocal

C_MAJOR = (0, "major")


@pytest.fixture(scope="module")
def vocal():
    return make_vocal()


def _match(notes, midi):
    return min(notes, key=lambda n: abs(n.centre_midi - midi))


def test_analysis_finds_notes_and_errors(vocal):
    y, sr = vocal
    pa = analyse_vocal(y, sr, PitchSettings(), key_hint=C_MAJOR)
    assert len(pa.notes) == len(PHRASE)
    for m, off, *_ in PHRASE:
        n = _match(pa.notes, m + off / 100)
        expected = off if m % 12 in (0, 2, 4, 5, 7, 9, 11) else (m + off / 100 - n.target_midi) * 100
        assert abs(n.deviation_cents - expected) < 6, (m, off, n.deviation_cents)


def test_vibrato_detected(vocal):
    y, sr = vocal
    pa = analyse_vocal(y, sr, PitchSettings(), key_hint=C_MAJOR)
    g = _match(pa.notes, 66.6)
    assert g.vibrato_rate_hz == pytest.approx(5.5, abs=0.6)
    assert g.vibrato_depth_cents == pytest.approx(70, rel=0.25)


def test_zero_strength_is_transparent(vocal):
    y, sr = vocal
    out, _ = correct_vocal(y, sr, PitchSettings(strength=0.0, drift=0.0), key_hint=C_MAJOR)
    assert np.array_equal(out, y)


def test_full_strength_fixes_notes_and_keeps_vibrato(vocal):
    y, sr = vocal
    s = PitchSettings(strength=1.0, drift=0.0)
    out, before = correct_vocal(y, sr, s, key_hint=C_MAJOR)
    assert len(out) == len(y)
    after = analyse_vocal(out, sr, PitchSettings(), key_hint=C_MAJOR)
    for m, off, dur, vib, *_ in PHRASE:
        b = _match(before.notes, m + off / 100)
        a = _match(after.notes, b.centre_midi + b.correction_cents / 100)
        if abs(b.deviation_cents) <= s.deadband_cents or abs(b.deviation_cents) > s.max_correction_cents:
            assert abs(a.deviation_cents - b.deviation_cents) < 6, "should be left alone"
        else:
            assert abs(a.deviation_cents) < 6, (m, off, a.deviation_cents)
        if vib:
            assert a.vibrato_depth_cents == pytest.approx(b.vibrato_depth_cents, rel=0.2)


def test_partial_strength_moves_part_way(vocal):
    y, sr = vocal
    out, _ = correct_vocal(y, sr, PitchSettings(strength=0.6, drift=0.0), key_hint=C_MAJOR)
    after = analyse_vocal(out, sr, PitchSettings(), key_hint=C_MAJOR)
    n = _match(after.notes, 60.1)  # C4 was +35c, should now be about +14c
    assert 6 < n.deviation_cents < 22

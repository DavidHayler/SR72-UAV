"""The original Suno bounce and stems must never be changed."""
import io
import os
import stat

import numpy as np
import pytest
import soundfile as sf

from mixmentor.studio import project as P


def _wav(seconds=1.0, sr=44100):
    buf = io.BytesIO()
    sf.write(buf, (0.1 * np.sin(np.arange(int(seconds * sr)) / 10)).astype(np.float32), sr, format="WAV")
    return buf.getvalue()


@pytest.fixture
def proj(tmp_path, monkeypatch):
    monkeypatch.setattr(P, "PROJECTS_DIR", tmp_path)
    return P.Project.create("My Song")


def test_originals_are_read_only_and_verified(proj):
    data = _wav()
    proj.import_bounce("My Song (Full Song).wav", data)
    proj.import_stem("My Song (Vocals).wav", data)
    for f in ("My Song (Full Song).wav", "My Song (Vocals).wav"):
        p = proj.original_path(f)
        assert p.read_bytes() == data
        assert not os.stat(p).st_mode & stat.S_IWUSR
    assert proj.verify_originals() == []


def test_tampering_is_detected(proj):
    proj.import_bounce("b.wav", _wav())
    p = proj.original_path("b.wav")
    os.chmod(p, stat.S_IWUSR | stat.S_IRUSR)
    p.write_bytes(_wav(2.0))
    assert proj.verify_originals() == ["b.wav"]


def test_renders_never_touch_originals(proj):
    proj.import_stem("v.wav", _wav())
    y, sr = proj.load("v.wav")
    name = proj.write_render("v-tuned", y * 0.5, sr, "tuned_vocal", "v.wav", {})
    assert (proj.folder / "renders" / name).exists()
    assert proj.verify_originals() == []


@pytest.mark.parametrize("name,role", [
    ("Song (Vocals).wav", "lead_vocal"), ("Song (Backing Vocals).wav", "backing_vocals"),
    ("Song (Drums).wav", "drums"), ("Song (Bass).wav", "bass"), ("Song (Guitar).wav", "guitar"),
    ("Song (Keyboard).wav", "keys"), ("Song (Other).wav", "other"),
    # Audacity exports named after the user's tracks
    ("Lead Vox.wav", "lead_vocal"), ("Lead Gtr.wav", "guitar"), ("Ac Gtr L.wav", "guitar"),
    ("Acoustic DI.wav", "guitar"), ("BVs.wav", "backing_vocals"), ("Vox Double.wav", "backing_vocals"),
    ("OH L.wav", "drums"), ("Bass Drum.wav", "drums"), ("Upright.wav", "bass"), ("Cello.wav", "strings"), ("Harmonium.wav", "keys"), ("Harms.wav", "backing_vocals"),
    ("Audio 1.wav", "other"), ("Track 3.wav", "other"), ("Vocals-01.wav", "lead_vocal"),
])
def test_suno_stem_roles(name, role):
    assert P.guess_role(name) == role

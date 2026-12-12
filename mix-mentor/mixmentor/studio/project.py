"""Studio projects: imported stems (Audacity, Suno, any DAW), the untouched original mix, and renders.

Layout on disk:
    data/projects/<project>/project.json
    data/projects/<project>/originals/   <- copies of what you imported, set READ-ONLY, never written again
    data/projects/<project>/renders/     <- everything the studio creates (tuned vocals, mixes)

The original mix/bounce and stems are fingerprinted (SHA-256) on import and checked every time the
project opens, so you can be sure it has never been altered.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
from datetime import datetime
from pathlib import Path

import numpy as np
import soundfile as sf

from mixmentor.history import DATA_DIR, slug

PROJECTS_DIR = DATA_DIR / "projects"

# Track/file names -> roles. Works with Suno names ("Song (Vocals).wav"), Audacity exports
# named after your tracks ("Lead Vox.wav", "Ac Gtr L.wav") and common studio shorthand.
# Checked in this order, so "Lead Gtr" is a guitar and "Bass Drum" is drums. Words are matched
# at the start of each word in the name; Audacity defaults like "Audio 1" become "other".
ROLE_KEYWORDS = [
    ("backing_vocals", ["backing", "bgv", "bv", "bvs", "harmony", "harmonies", "harms", "choir", "backup", "dbl", "double"]),
    ("drums", ["drum", "kick", "kik", "snare", "snr", "hat", "hh", "tom", "overhead", "oh", "room", "perc",
               "cajon", "shaker", "tamb", "brush", "cymbal", "ride", "beat"]),
    ("bass", ["bass", "upright"]),
    ("guitar", ["guitar", "gtr", "acoustic", "acous", "elec", "mandolin", "banjo", "uke", "ukulele", "dobro"]),
    ("keys", ["key", "piano", "pno", "organ", "rhodes", "wurli", "synth", "harmonium", "pad"]),
    ("strings", ["string", "str", "cello", "violin", "viola", "fiddle", "orch"]),
    ("lead_vocal", ["vocal", "vox", "voice", "lead", "sing", "vocals", "vo"]),
    ("other", []),
]
ROLES = [r for r, _ in ROLE_KEYWORDS]


def guess_role(filename: str) -> str:
    tokens = re.findall(r"[a-z]+", Path(filename).stem.lower())
    for role, words in ROLE_KEYWORDS:
        for w in words:
            # short shorthand ("oh", "bv", "vo") must be the whole word; longer words can start one
            if any(t == w or (len(w) >= 3 and t.startswith(w)) for t in tokens):
                return role
    return "other"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _make_read_only(path: Path) -> None:
    os.chmod(path, stat.S_IREAD | stat.S_IRGRP | stat.S_IROTH)


class Project:
    def __init__(self, folder: Path):
        self.folder = folder
        self.meta_path = folder / "project.json"
        self.meta = json.loads(self.meta_path.read_text())

    # ------------------------------------------------ creation / listing
    @classmethod
    def create(cls, name: str) -> "Project":
        folder = PROJECTS_DIR / slug(name)
        if (folder / "project.json").exists():
            return cls(folder)
        (folder / "originals").mkdir(parents=True, exist_ok=True)
        (folder / "renders").mkdir(exist_ok=True)
        meta = {"name": name, "created": datetime.now().isoformat(timespec="seconds"),
                "bounce": None, "stems": [], "renders": [], "pitch_settings": None}
        (folder / "project.json").write_text(json.dumps(meta, indent=1))
        return cls(folder)

    @staticmethod
    def list_all() -> list[str]:
        if not PROJECTS_DIR.exists():
            return []
        return [json.loads((d / "project.json").read_text())["name"]
                for d in sorted(PROJECTS_DIR.iterdir()) if (d / "project.json").exists()]

    @classmethod
    def open(cls, name: str) -> "Project":
        return cls(PROJECTS_DIR / slug(name))

    def save(self) -> None:
        self.meta_path.write_text(json.dumps(self.meta, indent=1))

    # ------------------------------------------------ importing
    def _store_original(self, filename: str, data: bytes) -> dict:
        dest = self.folder / "originals" / Path(filename).name
        if dest.exists():
            if _sha256(dest) == hashlib.sha256(data).hexdigest():
                return self._file_info(dest)
            dest = dest.with_name(f"{dest.stem}-{datetime.now():%H%M%S}{dest.suffix}")
        dest.write_bytes(data)
        _make_read_only(dest)
        return self._file_info(dest)

    def _file_info(self, path: Path) -> dict:
        info = sf.info(str(path))
        return {"file": path.name, "sha256": _sha256(path), "sample_rate": info.samplerate,
                "channels": info.channels, "duration_s": round(info.duration, 2)}

    def import_bounce(self, filename: str, data: bytes) -> None:
        self.meta["bounce"] = self._store_original(filename, data)
        self.save()

    def import_stem(self, filename: str, data: bytes, role: str | None = None) -> dict:
        info = self._store_original(filename, data)
        self.meta["stems"] = [s for s in self.meta["stems"] if s["file"] != info["file"]]
        info["role"] = role or guess_role(filename)
        info["analysis"] = None
        self.meta["stems"].append(info)
        self.save()
        return info

    def set_role(self, file: str, role: str) -> None:
        for s in self.meta["stems"]:
            if s["file"] == file:
                s["role"] = role
        self.save()

    def remove_stem(self, file: str) -> None:
        """Forget a stem. The original copy stays on disk (read-only) for safety."""
        self.meta["stems"] = [s for s in self.meta["stems"] if s["file"] != file]
        self.save()

    # ------------------------------------------------ access
    def original_path(self, file: str) -> Path:
        return self.folder / "originals" / file

    def stems_by_role(self, role: str) -> list[dict]:
        return [s for s in self.meta["stems"] if s["role"] == role]

    def verify_originals(self) -> list[str]:
        """Return the names of any original files that changed or went missing (should be none)."""
        bad = []
        items = self.meta["stems"] + ([self.meta["bounce"]] if self.meta["bounce"] else [])
        for it in items:
            p = self.original_path(it["file"])
            if not p.exists() or _sha256(p) != it["sha256"]:
                bad.append(it["file"])
        return bad

    def load(self, file: str, from_renders: bool = False) -> tuple[np.ndarray, int]:
        """Audio as float32 (channels, samples)."""
        p = (self.folder / "renders" / file) if from_renders else self.original_path(file)
        y, sr = sf.read(str(p), dtype="float32", always_2d=True)
        return y.T, sr

    def write_render(self, name: str, y: np.ndarray, sr: int, kind: str, source: str, settings: dict) -> str:
        fname = f"{slug(name)}-{datetime.now():%Y%m%d-%H%M%S}.wav"
        sf.write(str(self.folder / "renders" / fname), (y.T if y.ndim > 1 else y), sr, subtype="FLOAT")
        self.meta["renders"].append({"file": fname, "kind": kind, "source": source, "settings": settings,
                                     "created": datetime.now().isoformat(timespec="seconds")})
        self.save()
        return fname

    def latest_render(self, kind: str, source: str | None = None) -> dict | None:
        for r in reversed(self.meta["renders"]):
            if r["kind"] == kind and (source is None or r["source"] == source):
                if (self.folder / "renders" / r["file"]).exists():
                    return r
        return None

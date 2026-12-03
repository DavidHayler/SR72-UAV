"""Save each feedback session to disk so progress can be tracked across versions.

Layout:
    data/sessions/<song-slug>/<timestamp>__<version-slug>.json   (everything)
    data/sessions/<song-slug>/<timestamp>__<version-slug>.md     (readable feedback)
    data/references/<file>                                       (saved reference audio)
    data/references/<file>.analysis.json                         (cached reference analysis)
"""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
SESSIONS_DIR = DATA_DIR / "sessions"
REFS_DIR = DATA_DIR / "references"


def slug(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip()).strip("-").lower()
    return s or "untitled"


def save_session(song: str, version: str, record: dict) -> Path:
    folder = SESSIONS_DIR / slug(song)
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    base = folder / f"{stamp}__{slug(version)}"
    record = {"song": song, "version": version, "saved_at": datetime.now().isoformat(timespec="seconds"), **record}
    base.with_suffix(".json").write_text(json.dumps(record, indent=1))
    md = f"# {song} — {version}\n\n_Saved {record['saved_at']}_\n\n{record.get('feedback', '')}\n"
    base.with_suffix(".md").write_text(md)
    return base.with_suffix(".json")


def list_songs() -> list[str]:
    if not SESSIONS_DIR.exists():
        return []
    names = []
    for d in sorted(SESSIONS_DIR.iterdir()):
        sessions = load_sessions(d.name)
        if sessions:
            names.append(sessions[-1]["song"])
    return names


def load_sessions(song: str) -> list[dict]:
    folder = SESSIONS_DIR / slug(song)
    if not folder.exists():
        return []
    out = []
    for f in sorted(folder.glob("*.json")):
        try:
            rec = json.loads(f.read_text())
            rec["_file"] = str(f)
            out.append(rec)
        except json.JSONDecodeError:
            continue
    return out


def latest_feedback(song: str) -> str | None:
    s = load_sessions(song)
    return s[-1].get("feedback") if s else None


# ---------------------------------------------------------------- reference library

def save_reference(filename: str, data: bytes) -> Path:
    REFS_DIR.mkdir(parents=True, exist_ok=True)
    p = REFS_DIR / filename
    p.write_bytes(data)
    return p


def list_references() -> list[Path]:
    if not REFS_DIR.exists():
        return []
    return sorted(p for p in REFS_DIR.iterdir() if p.suffix.lower() in (".wav", ".mp3", ".flac", ".aiff", ".aif"))


def cached_reference_analysis(path: Path) -> dict | None:
    c = path.with_name(path.name + ".analysis.json")
    if c.exists() and c.stat().st_mtime >= path.stat().st_mtime:
        return json.loads(c.read_text())
    return None


def cache_reference_analysis(path: Path, payload: dict) -> None:
    path.with_name(path.name + ".analysis.json").write_text(json.dumps(payload))


def delete_reference(path: Path) -> None:
    path.unlink(missing_ok=True)
    path.with_name(path.name + ".analysis.json").unlink(missing_ok=True)

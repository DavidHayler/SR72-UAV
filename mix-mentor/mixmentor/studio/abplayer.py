"""Before/after A/B player.

Both versions play in sync; switching is instant (10 ms crossfade) and keeps your place
in the song, so you hear only the difference. Optional loudness matching makes sure a
version doesn't sound "better" just because it is louder.

Audio is written to ./static/ab/ and served by Streamlit's static file server
(enableStaticServing in .streamlit/config.toml), then decoded in the browser.
"""
from __future__ import annotations

import hashlib
import html
import json
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
import soundfile as sf

STATIC_DIR = Path(__file__).resolve().parents[2] / "static" / "ab"
KEEP = 12


def _publish(y: np.ndarray, sr: int) -> str:
    STATIC_DIR.mkdir(parents=True, exist_ok=True)
    data = (y.T if y.ndim > 1 else y).astype(np.float32)
    key = hashlib.sha1(data.tobytes()[:2_000_000] + str(data.shape).encode()).hexdigest()[:16]
    path = STATIC_DIR / f"{key}.wav"
    if not path.exists():
        sf.write(str(path), np.clip(data, -1, 1), sr, subtype="PCM_16")
        old = sorted(STATIC_DIR.glob("*.wav"), key=lambda p: p.stat().st_mtime)[:-KEEP]
        for p in old:
            p.unlink(missing_ok=True)
    return f"app/static/ab/{path.name}"


def loudness_match_db(a: np.ndarray, b: np.ndarray, sr: int) -> float:
    """Gain (dB) to apply to B so it is as loud as A."""
    m = pyln.Meter(sr)
    la = m.integrated_loudness((a.T if a.ndim > 1 else a))
    lb = m.integrated_loudness((b.T if b.ndim > 1 else b))
    if not (np.isfinite(la) and np.isfinite(lb)):
        return 0.0
    return float(np.clip(la - lb, -24, 24))


def ab_player_html(a: np.ndarray, b: np.ndarray, sr: int, label_a: str, label_b: str,
                   match_loudness: bool = True) -> str:
    gain_b = loudness_match_db(a, b, sr) if match_loudness else 0.0
    cfg = {"a": _publish(a, sr), "b": _publish(b, sr), "la": label_a, "lb": label_b, "gainB": gain_b}
    note = f"B level-matched by {gain_b:+.1f} dB" if match_loudness and abs(gain_b) >= 0.05 else ""
    return _TEMPLATE.replace("__CFG__", json.dumps(cfg)).replace("__NOTE__", html.escape(note))


_TEMPLATE = r"""
<div id="ab" style="font-family: 'Source Sans Pro', sans-serif; color: #31333f; padding: 4px 2px;">
  <div style="display:flex; gap:8px; align-items:center; flex-wrap:wrap;">
    <button id="play" class="b">▶ Play</button>
    <button id="selA" class="b sel">A</button>
    <button id="selB" class="b">B</button>
    <span id="now" style="font-weight:600; margin-left:6px;"></span>
    <span style="margin-left:auto; font-size:12px; color:#777;">Space = play/pause · Tab = switch A/B · __NOTE__</span>
  </div>
  <input id="seek" type="range" min="0" max="1000" value="0" style="width:100%; margin-top:10px;">
  <div style="display:flex; justify-content:space-between; font-size:12px; color:#777;">
    <span id="pos">0:00</span><span id="status">Loading audio…</span><span id="dur">0:00</span>
  </div>
</div>
<style>
 .b { border:1px solid #d0d0d6; background:#fff; border-radius:6px; padding:6px 14px; font-size:14px; cursor:pointer; }
 .b.sel { background:#257de0; color:#fff; border-color:#257de0; }
 .b:disabled { opacity:.4; cursor:default; }
</style>
<script>
const cfg = __CFG__;
const base = (() => { try { return window.parent.location.origin + "/"; } catch (e) { return "/"; } })();
const ctx = new (window.AudioContext || window.webkitAudioContext)();
let bufA, bufB, srcA, srcB, gA, gB, playing = false, which = "A", startedAt = 0, offset = 0;
const $ = id => document.getElementById(id);
const fmt = s => Math.floor(s / 60) + ":" + String(Math.floor(s % 60)).padStart(2, "0");
const trimB = Math.pow(10, cfg.gainB / 20);

async function load(url) {
  const r = await fetch(base + url);
  return await ctx.decodeAudioData(await r.arrayBuffer());
}
function duration() { return Math.max(bufA.duration, bufB.duration); }
function position() { return playing ? Math.min(offset + ctx.currentTime - startedAt, duration()) : offset; }
function label() { $("now").textContent = "Listening to " + which + ": " + (which === "A" ? cfg.la : cfg.lb); }

function start() {
  gA = ctx.createGain(); gB = ctx.createGain();
  gA.gain.value = which === "A" ? 1 : 0; gB.gain.value = which === "B" ? trimB : 0;
  srcA = ctx.createBufferSource(); srcA.buffer = bufA; srcA.connect(gA).connect(ctx.destination);
  srcB = ctx.createBufferSource(); srcB.buffer = bufB; srcB.connect(gB).connect(ctx.destination);
  const t = ctx.currentTime + 0.03;
  srcA.start(t, offset); srcB.start(t, offset);
  startedAt = t; playing = true; $("play").textContent = "❚❚ Pause";
  srcA.onended = () => { if (playing && position() >= duration() - 0.05) stop(true); };
}
function stop(toStart) {
  if (!playing) return;
  offset = toStart ? 0 : position();
  try { srcA.stop(); srcB.stop(); } catch (e) {}
  playing = false; $("play").textContent = "▶ Play";
}
function choose(w) {
  which = w;
  $("selA").classList.toggle("sel", w === "A"); $("selB").classList.toggle("sel", w === "B");
  if (playing) {
    const t = ctx.currentTime;
    gA.gain.setTargetAtTime(w === "A" ? 1 : 0, t, 0.003);
    gB.gain.setTargetAtTime(w === "B" ? trimB : 0, t, 0.003);
  }
  label();
}
$("play").onclick = () => { ctx.resume(); playing ? stop(false) : start(); };
$("selA").onclick = () => choose("A");
$("selB").onclick = () => choose("B");
$("seek").oninput = e => {
  const was = playing; if (was) stop(false);
  offset = e.target.value / 1000 * duration(); if (was) start();
};
document.addEventListener("keydown", e => {
  if (e.code === "Space") { e.preventDefault(); $("play").click(); }
  if (e.code === "Tab") { e.preventDefault(); choose(which === "A" ? "B" : "A"); }
});
setInterval(() => {
  if (!bufA) return;
  const p = position(); $("pos").textContent = fmt(p);
  if (playing) $("seek").value = Math.round(p / duration() * 1000);
}, 100);
["play", "selA", "selB"].forEach(id => $(id).disabled = true);
Promise.all([load(cfg.a), load(cfg.b)]).then(([a, b]) => {
  bufA = a; bufB = b; $("dur").textContent = fmt(duration()); $("status").textContent = "Ready";
  ["play", "selA", "selB"].forEach(id => $(id).disabled = false); label();
}).catch(err => { $("status").textContent = "Could not load audio: " + err; });
</script>
"""

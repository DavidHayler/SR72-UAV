"""Plotly charts. Colours: blue = your mix, orange = reference(s), grey = targets/guides."""
from __future__ import annotations

import math

import numpy as np
import plotly.graph_objects as go

from mixmentor.studio.pitch import midi_name

MIX = "#257de0"
REF = "#f47230"
GUIDE = "rgba(128,128,128,0.18)"
GUIDE_LINE = "rgba(128,128,128,0.6)"


def _layout(fig: go.Figure, title: str, height=360):
    fig.update_layout(
        title=dict(text=title, x=0, font=dict(size=15)),
        height=height,
        margin=dict(l=10, r=10, t=50, b=10),
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1),
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="rgba(128,128,128,0.15)")
    return fig


def spectrum_chart(mix_name, mix_f, mix_db, ref_curve=None, ref_label="Reference"):
    fig = go.Figure()
    # Shade the two problem zones for acoustic recordings.
    for lo, hi, label in ((100, 250, "mud / boom"), (2000, 5000, "harshness")):
        fig.add_vrect(x0=lo, x1=hi, fillcolor=GUIDE, line_width=0)
        fig.add_annotation(x=math.log10((lo * hi) ** 0.5), xref="x", y=0.02, yref="paper", text=label,
                           showarrow=False, font=dict(size=10, color="gray"))
    fig.add_trace(go.Scatter(x=mix_f, y=mix_db, name=mix_name, line=dict(color=MIX, width=2),
                             hovertemplate="%{x:.0f} Hz: %{y:.1f} dB<extra></extra>"))
    if ref_curve is not None:
        fig.add_trace(go.Scatter(x=ref_curve[0], y=ref_curve[1], name=ref_label, line=dict(color=REF, width=2),
                                 hovertemplate="%{x:.0f} Hz: %{y:.1f} dB<extra></extra>"))
    fig.update_xaxes(type="log", title="Frequency (Hz)", range=[1.3, 4.3],
                     tickvals=[20, 50, 100, 250, 500, 1000, 2000, 5000, 10000, 20000],
                     ticktext=["20", "50", "100", "250", "500", "1k", "2k", "5k", "10k", "20k"])
    fig.update_yaxes(title="Relative level (dB)")
    return _layout(fig, "Average spectrum (1/6-octave smoothed, 0 dB = loudest region)")


def band_chart(mix_name, mix_bands: dict, ref_bands: dict | None = None, ref_label="Reference"):
    names = list(mix_bands.keys())
    labels = [n.replace("_", "-") for n in names]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=labels, y=[mix_bands[n]["energy_pct"] for n in names], name=mix_name,
                         marker_color=MIX, hovertemplate="%{x}: %{y:.1f}%<extra></extra>"))
    if ref_bands:
        fig.add_trace(go.Bar(x=labels, y=[ref_bands[n]["energy_pct"] for n in names], name=ref_label,
                             marker_color=REF, hovertemplate="%{x}: %{y:.1f}%<extra></extra>"))
    fig.update_layout(barmode="group", bargap=0.3, bargroupgap=0.08)
    fig.update_yaxes(title="Share of energy (%)")
    return _layout(fig, "Energy by band", height=320)


def loudness_chart(times, lufs, target: tuple[float, float], sections: list[dict] | None = None):
    fig = go.Figure()
    fig.add_hrect(y0=target[0], y1=target[1], fillcolor=GUIDE, line_width=0,
                  annotation_text="integrated LUFS target", annotation_position="bottom right",
                  annotation_font=dict(size=10, color="gray"))
    for s in sections or []:
        if s["start_s"] > 0:
            fig.add_vline(x=s["start_s"], line=dict(color=GUIDE_LINE, width=1, dash="dot"))
        fig.add_annotation(x=s["start_s"], y=1, yref="paper", text=s["label"], showarrow=False,
                           xanchor="left", font=dict(size=11))
    fig.add_trace(go.Scatter(x=times, y=lufs, name="Short-term loudness", line=dict(color=MIX, width=2),
                             hovertemplate="%{x:.0f}s: %{y:.1f} LUFS<extra></extra>"))
    fig.update_xaxes(title="Time (s)")
    fig.update_yaxes(title="LUFS (3 s window)")
    return _layout(fig, "Loudness over time (dotted lines = detected sections)")


def correlation_chart(times, values):
    fig = go.Figure()
    fig.add_hline(y=0, line=dict(color=GUIDE_LINE, width=1))
    fig.add_trace(go.Scatter(x=times, y=values, name="Phase correlation", line=dict(color=MIX, width=2),
                             hovertemplate="%{x:.1f}s: %{y:.2f}<extra></extra>"))
    fig.update_xaxes(title="Time (s)")
    fig.update_yaxes(title="Correlation", range=[-1, 1])
    return _layout(fig, "Phase correlation over time (+1 = mono, 0 = very wide, below 0 = phase trouble)", height=280)


def progress_chart(versions: list[str], values: list, title: str, unit: str, target=None):
    fig = go.Figure()
    if target:
        fig.add_hrect(y0=target[0], y1=target[1], fillcolor=GUIDE, line_width=0)
    fig.add_trace(go.Scatter(x=versions, y=values, mode="lines+markers", line=dict(color=MIX, width=2),
                             marker=dict(size=9), name=title, hovertemplate="%{x}: %{y}" + unit + "<extra></extra>"))
    fig.update_yaxes(title=unit.strip())
    fig.update_layout(showlegend=False)
    return _layout(fig, title, height=280)


def pitch_chart(pa) -> go.Figure:
    fig = go.Figure()
    after = pa.midi + pa.correction_cents / 100
    fig.add_trace(go.Scatter(x=pa.times, y=pa.midi, name="As sung", line=dict(color=GUIDE_LINE, width=1.5),
                             hovertemplate="%{x:.2f}s · %{customdata}<extra>As sung</extra>",
                             customdata=[_cents_label(m) for m in pa.midi]))
    fig.add_trace(go.Scatter(x=pa.times, y=after, name="After correction", line=dict(color=MIX, width=2),
                             hovertemplate="%{x:.2f}s · %{customdata}<extra>After</extra>",
                             customdata=[_cents_label(m) for m in after]))
    xs, ys = [], []
    for n in pa.notes:
        xs += [n.start_s, n.end_s, None]
        ys += [n.target_midi, n.target_midi, None]
    fig.add_trace(go.Scatter(x=xs, y=ys, name="Target note", mode="lines",
                             line=dict(color=REF, width=2, dash="dot"), hoverinfo="skip"))
    v = pa.midi[~np.isnan(pa.midi)]
    lo, hi = (int(np.floor(v.min())) - 1, int(np.ceil(v.max())) + 1) if v.size else (48, 72)
    ticks = list(range(lo, hi + 1))
    fig.update_yaxes(tickvals=ticks, ticktext=[midi_name(t) for t in ticks], range=[lo, hi],
                     gridcolor="rgba(128,128,128,0.15)", title="Note")
    fig.update_xaxes(title="Time (s)", rangeslider=dict(visible=True, thickness=0.06))
    fig.update_layout(height=430, margin=dict(l=10, r=10, t=40, b=10), hovermode="closest",
                      title=dict(text="Vocal pitch — zoom in by dragging; grey = as sung, blue = corrected", x=0,
                                 font=dict(size=15)),
                      legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1))
    return fig


def _cents_label(m: float) -> str:
    if np.isnan(m):
        return "–"
    r = int(round(m))
    return f"{midi_name(r)} {((m - r) * 100):+.0f}c"

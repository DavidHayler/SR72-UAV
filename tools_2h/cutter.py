"""Cut a print-oriented SR-72 part into shorter prints.

Cuts are horizontal in the part's own print orientation, so every piece prints
exactly the layers it printed before: no new overhangs, no supports.
Each cut gets a glue flange on both sides (3 mm wide, the depth of the skin
plus lattice ribs, so it adds almost nothing to the inside), 45-degree chamfered
underneath on the lower piece, and optionally a 1 mm locating lip on the lower
piece that the upper piece's flange drops over.
"""
import numpy as np
import manifold3d as m3

CS = m3.CrossSection
BAND = 2.5          # flange width from the outer skin
FL_H = 1.0          # flange thickness each side
CH_H = 3.0          # 45 deg chamfer under the lower flange
LIP_IN, LIP_OUT = 4.2, 3.2   # lip ring, measured in from the skin
LIP_H = 2.0
STEP = 0.25
EMPTY = CS()


def ring_area(r):
    x, y = r[:, 0], r[:, 1]
    return 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)


def sections(M, z, close=None):
    """material, filled envelope H, small holes, 'missing skin' strip.
    close=None decides by itself whether the section is open (hatch) and needs closing."""
    mat = M.slice(z)
    rings = mat.to_polygons()
    outer = [r for r in rings if ring_area(r) > 0]
    filled = CS(outer) if outer else EMPTY
    small = [r[::-1] for r in rings if ring_area(r) < 0 and -ring_area(r) < 400]
    holes = CS(small) if small else EMPTY
    H = filled
    if filled.area() > 0:
        closed = filled.offset(35).offset(-35)
        if close is None:
            close = filled.area() / max(closed.area(), 1e-9) < 0.5   # open section (hatch)
        if close:
            H = closed
    env = H - H.offset(-0.7)
    missing = env - mat.offset(0.3)
    missing = CS([r for r in missing.to_polygons() if abs(ring_area(r)) > 0.5]) if missing.area() > 0 else EMPTY
    return mat, H, holes, missing


def is_open(M, z):
    f = M.slice(z).to_polygons()
    filled = CS([r for r in f if ring_area(r) > 0])
    return filled.area() / max(filled.offset(35).offset(-35).area(), 1e-9) < 0.5


def inner_side(M, z, H0, missing):
    """Everything on the inside of the outer skin at height z, near the z0 outline H0
    (plus the material itself). Stable for open (hatch) sections."""
    mat = M.slice(z)
    T = H0.offset(9) - H0.offset(-5) - missing.offset(4.0) - mat.offset(0.05)
    rim = H0.offset(9) - H0.offset(8.7)
    keep = [c for c in T.decompose() if (c ^ rim).area() < 1e-6]
    inside = CS.batch_boolean(keep, m3.OpType.Add) if keep else EMPTY
    return inside + mat


def ring(H, outer_in, inner_in):
    a = H if outer_in == 0 else H.offset(-outer_in)
    return a - H.offset(-inner_in)


def slab(cs, z0, z1):
    if cs.is_empty() or cs.area() < 0.05:
        return None
    return m3.Manifold.extrude(cs, z1 - z0).translate((0, 0, z0))


def union(parts):
    parts = [p for p in parts if p is not None]
    return m3.Manifold.batch_boolean(parts, m3.OpType.Add) if parts else m3.Manifold()


def outside_air(M, z, H0, missing):
    """Air on the outer side of the skin at height z (near the z0 outline H0)."""
    mat = M.slice(z)
    big = H0.offset(30)
    T = H0.offset(9) - H0.offset(-5) - missing.offset(4.0) - mat.offset(0.02)
    rim = H0.offset(9) - H0.offset(8.7)
    outs = [c for c in T.decompose() if (c ^ rim).area() > 1e-6]
    out = (big - H0.offset(9))
    if outs:
        out = out + CS.batch_boolean(outs, m3.OpType.Add)
    return out, mat


def skin_band(M, z, H0, missing, keep_out, w_out, w_in=0.0):
    out, mat = outside_air(M, z, H0, missing)
    inner = out.offset(w_in) if w_in > 0 else out
    b = (out.offset(w_out) - inner) - keep_out
    b = b ^ (H0.offset(9) - H0.offset(-8))
    return b, mat


def clean(cs, amin=0.8):
    if cs.is_empty():
        return cs
    keep = [c for c in cs.decompose() if c.area() > amin]
    return CS.batch_boolean(keep, m3.OpType.Add) if keep else EMPTY


def cut(M, z0, lip=True):
    op = is_open(M, z0)
    mat, H, holes, missing = sections(M, z0, op)
    keep_out = missing.offset(3.5) + holes.offset(0.3)
    band = ring(H, 0, BAND) - keep_out
    lower_add, upper_add = [], []
    # lower flange + 45 deg chamfer beneath it (lower flange also carries the lip)
    wl = LIP_IN if lip else BAND
    # one 'inside the skin' region valid over the whole joint height, so every slab
    # uses the same outline and the chamfer stays a clean 45 degrees
    I = inner_side(M, z0 + 1e-3, H, missing)
    ref = (band ^ I).area()
    for zz in np.arange(z0 - FL_H - wl, z0 + FL_H + 1e-6, STEP):
        Iz = inner_side(M, zz + 1e-3, H, missing)
        if (band ^ Iz).area() >= 0.7 * ref:      # skip heights where the skin outline leaks
            I = I ^ Iz
    zb = z0 - STEP
    while zb > z0 - FL_H - wl - 1e-6:
        w = min(wl, (zb + STEP) - (z0 - FL_H - wl))
        lower_add.append(slab((ring(H, 0, w) - keep_out) ^ I, zb, zb + STEP))
        zb -= STEP
    # upper flange
    for zb in np.arange(z0, z0 + FL_H - 1e-6, STEP):
        upper_add.append(slab(band ^ I, zb, zb + STEP))
    # locating lip on the lower piece, 0.2 mm inside the upper flange
    if lip:
        L = ring(H, LIP_OUT, LIP_IN) - missing.offset(4.5) - holes.offset(0.3)
        for zb in np.arange(z0, z0 + LIP_H - 1e-6, STEP):
            Lz = (L ^ I) - M.slice(zb + 1e-3).offset(0.3) - M.slice(zb + STEP - 1e-3).offset(0.3)
            lower_add.append(slab(clean(Lz, 1.0), zb, zb + STEP))
    up, lo = M.split_by_plane((0, 0, 1), z0)
    lo = union([lo] + lower_add)
    up = union([up] + upper_add)
    return lo, up


def split_part(M, cuts, lip=True):
    """cuts ascending -> list of pieces bottom to top, each dropped to z=0."""
    pieces, rest = [], M
    for z0 in cuts:
        lo, up = cut(rest, z0, lip)
        pieces.append(lo)
        rest = up
    pieces.append(rest)
    out = []
    for p in pieces:
        zmin = p.bounding_box()[2]
        out.append(p.translate((0, 0, -zmin)))
    return out

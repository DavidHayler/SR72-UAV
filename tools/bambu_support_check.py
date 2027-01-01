# Bambu Studio support check for the SR-72 UAV parts.
# Re-implements the overhang detection Bambu Studio uses for tree (auto)
# supports (src/libslic3r/Support/TreeSupport.cpp, detect_overhangs):
#   - threshold = support_threshold_angle + 1 deg (30 -> 31)
#   - slices reduced to what one 0.42 mm line can print (lslices_extrudable)
#   - "remove small overhangs" filter, cantilever and sharp-tail detection
# Bridges up to max_bridge_length (10 mm by default) are printed without
# support by Bambu; the report lists each spot's span so you can compare.
# Usage:  python3 tools/bambu_support_check.py abs_asa_bambu/stl/*.stl
"""Bambu Studio tree(auto) overhang detection, reproduced from
bambulab/BambuStudio src/libslic3r/Support/TreeSupport.cpp detect_overhangs():
  thresh = support_threshold_angle + 1  (30 -> 31 deg)
  overhang(layer) = slice - offset(lower_slice, layer_h / tan(thresh))
  clusters of overhang across layers; 'remove small overhangs' (default on)
  drops a cluster unless it is a cantilever or sharp tail, when
    per-layer: every layer eroded by w/2 is no wider than w, avg width < w/2,
               avg area < 2mm^2, height < 3 mm, or
    merged footprint eroded by 2.5w vanishes, or its bbox < 2 mm and height < 1 mm.
  cantilever: a contour fully floating beyond lower+w, or farthest point > 3 mm out.
  sharp tail: island not touching the layer below (always supported).
Usage: python bambucheck.py part.stl [...]
"""
import sys, json, math, numpy as np, trimesh
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union
from multiprocessing import Pool

LH, W, ANG = 0.2, 0.42, 31.0
OFF = LH / math.tan(math.radians(ANG))
J = dict(join_style=2, mitre_limit=3.0)

def polys(sec):
    if sec is None: return MultiPolygon()
    p2, T = sec.to_2D(to_3D=np.eye(4))  # fixed frame: x,y stay x,y
    g = unary_union([p for p in p2.polygons_full])
    return g.buffer(0).simplify(0.01)

def parts(g):
    if g.is_empty: return []
    return list(g.geoms) if hasattr(g, 'geoms') else [g]

def check(path):
    m = trimesh.load(path, force='mesh')
    m.apply_translation([0, 0, -m.bounds[0][2]])
    top = m.bounds[1][2]
    zs = np.arange(LH/2, top, LH) + 0.0003
    secs = m.section_multiplane(plane_origin=[0, 0, 0], plane_normal=[0, 0, 1], heights=zs)
    S = []
    for s in secs:
        if s is None: S.append(MultiPolygon()); continue
        g = unary_union([p for p in s.polygons_full]).buffer(0).simplify(0.01)
        # Bambu lslices_extrudable: drop anything narrower than one line width
        g = g.intersection(g.buffer(-W/2, **J).buffer(W, **J))
        S.append(g)
    clusters = []  # dict(layers={i:geom}, cant=bool, tail=bool)
    open_ = []
    tails = []
    for i in range(1, len(S)):
        cur, low = S[i], S[i-1]
        if cur.is_empty: continue
        lowoff = low.buffer(OFF, **J)
        ov = cur.difference(lowoff)
        lowW = low.buffer(W, **J)
        lowfar = lowoff.buffer(max(W - OFF, 0) + 0.1, **J)
        # sharp tails: islands with nothing below
        for isl in parts(cur):
            if isl.area > 0.05 and not isl.buffer(0.1*W).intersects(low) and i > 1 and not isl.buffer(0.1*W).intersects(S[i-2]):
                if not isl.buffer(-0.1*W).is_empty:
                    tails.append((round(zs[i], 2), round(isl.area, 2), [round(c, 1) for c in isl.centroid.coords[0]]))
        for p in parts(ov):
            if p.area < 1e-4: continue
            cant = False
            for ring in [p.exterior] + list(p.interiors):
                pts = np.asarray(ring.coords)
                if not any(lowW.contains(Polygon([(x+1e-3, y), (x, y+1e-3), (x-1e-3, y)]).centroid) for x, y in pts[::max(1, len(pts)//60)]):
                    cant = True; break
            if not cant:
                b = p.intersection(lowfar)
                if not b.is_empty:
                    d = max(b.boundary.distance(Polygon([(x, y), (x+1e-4, y), (x, y+1e-4)])) for x, y in np.asarray(p.exterior.coords)[::max(1, len(p.exterior.coords)//80)])
                    cant = d > 3.0
            dil = p.buffer(W, **J)
            hit = None
            for c in open_:
                prev = c['layers'].get(i-1) or c['layers'].get(i)
                if c['last'] >= i - 1 and prev and unary_union(prev).intersects(dil):
                    hit = c; break
            if hit is None:
                hit = dict(layers={}, cant=False, geom=dil, last=i, first=i); clusters.append(hit); open_.append(hit)
            hit['layers'].setdefault(i, []).append(p)
            hit['geom'] = dil if hit['last'] < i else hit['geom'].union(dil)
            hit['last'] = i
            hit['cant'] |= cant
        open_ = [c for c in open_ if c['last'] >= i - 1]
    kept = []
    for c in clusters:
        L = c['layers']; h = (max(L) - min(L) + 1) * LH
        allsmall = True; wsum = asum = 0
        for k, ps in L.items():
            g = unary_union(ps); er = g.buffer(-W/2, **J); nw = 0
            for q in parts(er):
                x0, y0, x1, y1 = q.bounds; nw = max(nw, min(x1-x0, y1-y0))
            if nw > W: allsmall = False
            wsum += nw; asum += g.area
        nl = max(L) - min(L) + 1
        n = len(L); small = allsmall and wsum/n < W/2 and asum/n < 4 and nl < 3
        raw = unary_union([q for ps in L.values() for q in ps])
        merged = unary_union([q.buffer(W, **J) for ps in L.values() for q in ps])
        if not small:
            er = merged.buffer(-2.5*W, **J)
            if er.is_empty: small = True
            else:
                x0, y0, x1, y1 = er.bounds
                small = (x1-x0) < 2 and (y1-y0) < 2
        if c['cant'] or not small:
            r_ = 0
            while not raw.buffer(-r_-0.1).is_empty and r_ < 20: r_ += 0.1
            kept.append(dict(span=round(2*r_+0.2, 1), z=[round(zs[min(L)], 1), round(zs[max(L)], 1)], area=round(raw.area, 2),
                             xy=[round(v, 1) for v in raw.centroid.coords[0]], cant=c['cant'], small=small))
    kept.sort(key=lambda d: -d['area'])
    return dict(part=path.split('/')[-1], layers=len(S), needs_support=len(kept) + len(tails),
                clusters=kept[:12], tails=tails[:12], total_area=round(sum(k['area'] for k in kept), 1))

if __name__ == '__main__':
    with Pool(min(8, len(sys.argv) - 1)) as pool:
        for r in pool.imap(check, sys.argv[1:]):
            print(json.dumps(r), flush=True)

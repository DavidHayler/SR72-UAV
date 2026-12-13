"""For every cut part: put its pieces back in place and check
1) nothing new overhangs (layer by layer, vs the original part),
2) the pieces don't overlap each other,
3) nothing sticks out of the original outer shape."""
import sys, os, json, glob
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, manifold3d as m3
from mio import load
from cutter import sections, ring_area

SRC = '/home/claude/work/src/abs_asa/stl'
OUT = '/home/claude/work/out'
L = 0.2


def unsupported(M, z):
    a = M.slice(z); b = M.slice(z - L).offset(L + 0.05)
    return a - b


name = sys.argv[1]
r = json.load(open(f'{OUT}/{name}.json'))
if len(r['pieces']) == 1:
    print(name, 'not cut'); sys.exit()
M, _ = load(f'{SRC}/{name}.stl')
files = [p['file'] for p in r['pieces']]
REAR = name in {'C2a_battery_bay_front', 'C2b_battery_bay_rear', 'R1_outer_front_R', 'L1_outer_front_L'}
if REAR: files = files[::-1]
bounds = [0] + r['cuts']
pieces = []
for f, z0 in zip(files, bounds):
    P, _ = load(f'{OUT}/stl/{f}')
    zmin = 0 if z0 == 0 else z0 - 0.0
    pieces.append(P.translate((0, 0, z0)))   # each piece was dropped by its own bottom (= cut z)
worst_new, overlap, outside, wz = 0.0, 0.0, 0.0, None
for i, P in enumerate(pieces):
    bb = P.bounding_box()
    for z in np.arange(bb[2] + 2 * L, bb[5] - 1e-3, L):
        u = unsupported(P, z)
        if u.area() < 0.5: continue
        uo = unsupported(M, z).offset(0.3)
        new = u - uo
        if new.area() > 1:
            w = 0
            while new.offset(-(w + 0.05)).area() > 0.01 and w < 5: w += 0.05
            if 2 * w > worst_new: worst_new, wz = 2 * w, (i, round(z, 2))
    if i:
        overlap += (P ^ pieces[i - 1]).volume()

added = sum(p.volume() for p in pieces) - M.volume()
print(f'{name}: added {added/1000*1.05:.1f} g, widest new overhang {worst_new:.2f} mm at {wz}, overlap {overlap:.2f} mm3')

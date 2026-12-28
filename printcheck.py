"""Slicer-style support check for every STL in stl/.

Each part is sliced at 0.2 mm layers. Material in a layer that is not within
0.45 mm (45-deg overhang at 0.2 mm layers + half an extrusion width) of the
layer below is 'unsupported'. Slivers thinner than 1 mm are ignored (any
printer handles them). Remaining islands are reported with their size and the
widest unsupported span, so short bridges (hole roofs) can be told apart
from real overhangs.
"""
import glob
import os
import sys
import numpy as np
import trimesh
from manifold3d import Manifold, Mesh, JoinType

LAYER = 0.2
ALLOW = 0.45
SLIVER = 0.5


def load(path):
    tm = trimesh.load(path)
    return Manifold(Mesh(vert_properties=np.asarray(tm.vertices, np.float32),
                         tri_verts=np.asarray(tm.faces, np.uint32)))


def check(path):
    m = load(path)
    top = m.bounding_box()[5]
    prev = None
    islands = []
    z = LAYER / 2
    while z < top:
        cs = m.slice(z)
        if prev is not None:
            un = cs - prev.offset(ALLOW, JoinType.Round)
            un = un.offset(-SLIVER, JoinType.Round).offset(SLIVER, JoinType.Round)
            for piece in un.decompose():
                a = piece.area()
                if a < 2.0:
                    continue
                # widest unsupported span ~ 2 x max erosion distance that survives
                w = 0.0
                for d in (0.5, 1, 2, 3, 5, 8, 12, 20):
                    if piece.offset(-d, JoinType.Round).area() > 0:
                        w = 2 * d
                bb = piece.bounds()
                islands.append(dict(z=round(z, 1), area=a, width=w,
                                    xy=((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2),
                                    len=max(bb[2] - bb[0], bb[3] - bb[1])))
        prev = cs
        z += LAYER
    return islands


def summarize(name, islands):
    tot = sum(i["area"] for i in islands)
    worst = max([i["width"] for i in islands], default=0)
    # group consecutive-layer islands at similar xy into features
    feats = []
    for i in islands:
        for f in feats:
            if abs(f["z"] - i["z"]) < 1.0 and np.hypot(f["xy"][0] - i["xy"][0], f["xy"][1] - i["xy"][1]) < 15:
                f["area"] += i["area"]
                f["width"] = max(f["width"], i["width"])
                f["len"] = max(f["len"], i["len"])
                f["z"] = i["z"]
                break
        else:
            feats.append(dict(i))
    feats.sort(key=lambda f: -f["area"])
    return tot, worst, feats


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    files = sys.argv[1:] or sorted(glob.glob(os.path.join(here, "abs_asa_bambu", "stl", "*.stl")))
    out = []
    for f in files:
        name = os.path.basename(f)[:-4]
        isl = check(f)
        tot, worst, feats = summarize(name, isl)
        line = f"{name:30s} unsupported {tot:7.1f} mm2 in {len(feats):3d} features; widest unsupported span {worst:4.1f} mm"
        out.append(line)
        print(line, flush=True)
        for ft in feats[:6]:
            s = (f"      z={ft['z']:6.1f}  area {ft['area']:6.1f} mm2  span<= {ft['width']:4.1f} mm  "
                 f"length {ft['len']:5.1f} mm  at ({ft['xy'][0]:.0f},{ft['xy'][1]:.0f})")
            out.append(s)
            print(s, flush=True)
    with open(os.path.join(here, "abs_asa_bambu", "printcheck_report.txt"), "w") as fh:
        fh.write("\n".join(out) + "\n")

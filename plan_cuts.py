"""Plan chordwise cut positions so every piece prints in <= a time budget.

Print time is modelled per millimetre of print height (x, the print axis of
every airframe module) as  k * perimeter(x) + c * area(x), with k, c fitted to
PrusaSlicer's real times of the existing parts (print_jobs/abs_asa_part_times.json).
Cuts avoid features that must not be split (magnet bosses, strap slots, the
antenna hole) and keep the fixed joints.

    python3 plan_cuts.py            -> prints cut lists for build.py
"""
import json
import os
import sys
import numpy as np
import trimesh
from manifold3d import Manifold, Mesh

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, "abs_asa", "assembly")


def load(name):
    t = trimesh.load(os.path.join(A, name + ".stl"))
    return Manifold(Mesh(vert_properties=np.asarray(t.vertices, np.float32),
                         tri_verts=np.asarray(t.faces, np.uint32)))


def profile(m, x0, x1):
    """perimeter and area of x-slices, 1 mm apart, over [x0, x1)."""
    r = m.rotate([0, -90, 0])          # +x -> +z
    xs = np.arange(np.floor(x0) + 0.5, x1, 1.0)
    per, area = [], []
    for x in xs:
        cs = r.slice(float(x))
        p = 0.0
        for loop in cs.to_polygons():
            lp = np.asarray(loop)
            p += np.linalg.norm(np.roll(lp, -1, 0) - lp, axis=1).sum()
        per.append(p)
        area.append(cs.area())
    return xs, np.array(per), np.array(area)


def fit(parts, times, t0=0.12):
    """time = t0 + k * sum(perimeter per mm); report each part's error."""
    P = {n: profile(m, m.bounding_box()[0], m.bounding_box()[3])[1].sum() for n, m in parts.items()}
    num = sum((times[n] - t0) * P[n] for n in P)
    den = sum(P[n] ** 2 for n in P)
    k = num / den
    for n in P:
        print(f"   {n:26s} real {times[n]:5.2f} h  model {t0 + k * P[n]:5.2f} h", file=sys.stderr)
    return np.array([k, 0.0, t0])


def plan(xs, dens, fixed, forbid, budget, t0):
    """Greedy: walk along x, cut before the running time exceeds the budget.
    Fixed cuts always cut; forbidden zones are skipped backwards."""
    cuts = []
    acc = t0
    last = xs[0] - 0.5
    for x, d in zip(xs, dens):
        if any(abs(x - f) < 0.6 for f in fixed):
            cuts.append(min(fixed, key=lambda f: abs(x - f)))
            acc = t0 + d
            last = x
            continue
        if acc + d > budget:
            c = x - 0.5
            while any(lo <= c <= hi for lo, hi in forbid) and c > last + 5:
                c -= 1.0
            cuts.append(round(c, 1))
            acc = t0 + dens[(xs >= c)][: int(x - c) + 1].sum()
            last = c
        else:
            acc += d
    return sorted(set(cuts))


def main(budget=1.65, t0=0.12):
    times = json.load(open(os.path.join(HERE, "print_jobs", "abs_asa_part_times.json")))
    centre_names = ["C1_nose_camera", "C2a_battery_bay_front", "C2b_battery_bay_rear",
                    "C3a_avionics_bay_front", "C3b_avionics_bay_mid", "C3c_avionics_bay_rear",
                    "C4_tail_nacelles"]
    outer_names = ["R1_outer_front_R", "R2_outer_rear_R"]
    parts = {n: load(n) for n in centre_names + outer_names}
    k = fit(parts, times)
    print("time model: h = %.2f + %.3e * perimeter_mm" % (k[2], k[0]), file=sys.stderr)

    centre = None
    for n in centre_names:
        centre = parts[n] if centre is None else centre + parts[n]
    bb = centre.bounding_box()
    xs, p, a = profile(centre, bb[0], bb[3])
    dens = k[0] * p + k[1] * a
    forbid = [(110 - 7, 110 + 7), (258 - 7, 258 + 7), (286 - 7, 286 + 7), (318 - 7, 318 + 7),
              (466 - 6, 466 + 6), (540, 560)]   # magnets, antenna, firewall face
    c_cuts = plan(xs, dens, fixed=[92.0, 272.0], forbid=forbid, budget=budget, t0=t0)

    outer = parts["R1_outer_front_R"] + parts["R2_outer_rear_R"]
    bb = outer.bounding_box()
    xs2, p2, a2 = profile(outer, bb[0], bb[3])
    dens2 = k[0] * p2 + k[1] * a2
    o_cuts = plan(xs2, dens2, fixed=[425.0], forbid=[(585, 620)], budget=budget, t0=t0)

    def est(xs_, d_, cuts, x0, x1):
        edges = [x0] + cuts + [x1]
        return [(edges[i], edges[i + 1], t0 + d_[(xs_ >= edges[i]) & (xs_ < edges[i + 1])].sum())
                for i in range(len(edges) - 1)]
    out = dict(centre_cuts=c_cuts, outer_cuts=o_cuts,
               centre_pieces=est(xs, dens, c_cuts, xs[0] - 0.5, xs[-1] + 0.5),
               outer_pieces=est(xs2, dens2, o_cuts, xs2[0] - 0.5, xs2[-1] + 0.5))
    print(json.dumps(out, indent=1, default=float))
    return out


if __name__ == "__main__":
    main(*(float(v) for v in sys.argv[1:]))


def plan_even(budget=1.55, t0=0.12):
    """Per-part calibrated density; each run between fixed joints is divided
    into the fewest equal-time pieces that keep every piece <= budget."""
    times = json.load(open(os.path.join(HERE, "print_jobs", "abs_asa_part_times.json")))
    groups = {
        "centre": (["C1_nose_camera", "C2a_battery_bay_front", "C2b_battery_bay_rear",
                    "C3a_avionics_bay_front", "C3b_avionics_bay_mid", "C3c_avionics_bay_rear",
                    "C4_tail_nacelles"], [92.0, 272.0],
                   []),
        "outer": (["R1_outer_front_R", "R2_outer_rear_R"], [425.0], []),
    }
    result = {}
    for gname, (names, fixed, forbid) in groups.items():
        xs_all, d_all = [], []
        for n in names:
            m = load(n)
            bb = m.bounding_box()
            xs, p, _ = profile(m, bb[0], bb[3])
            d = p * (times[n] - t0) / p.sum()          # calibrated to the real sliced time
            xs_all.append(xs)
            d_all.append(d)
        xs = np.concatenate(xs_all)
        d = np.concatenate(d_all)
        o = np.argsort(xs)
        xs, d = xs[o], d[o]
        edges = [xs[0] - 0.5] + fixed + [xs[-1] + 0.5]
        cuts, pieces = [], []
        for a, b in zip(edges[:-1], edges[1:]):
            sel = (xs >= a) & (xs < b)
            tot = d[sel].sum()
            n = int(np.ceil(tot / (budget - t0)))
            cum = np.cumsum(d[sel])
            seg_cuts = []
            for i in range(1, n):
                target = tot * i / n
                c = float(xs[sel][np.searchsorted(cum, target)] - 0.5)
                for lo, hi in forbid:                   # move out of no-cut zones
                    if lo <= c <= hi:
                        c = lo - 0.5 if c - lo < hi - c else hi + 0.5
                seg_cuts.append(round(c))
            e2 = [a] + seg_cuts + [b]
            for i in range(len(e2) - 1):
                t = t0 + d[(xs >= e2[i]) & (xs < e2[i + 1])].sum()
                pieces.append((e2[i], e2[i + 1], round(float(t), 2)))
            cuts += seg_cuts
        result[gname] = dict(cuts=sorted(cuts), pieces=pieces)
    return result

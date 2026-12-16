"""
Bed layouts / print jobs for the Prusa MK3 (250 x 210 mm, 210 mm tall).

    python3 layout.py            -> print_jobs/lwpla/ and print_jobs/abs_asa/
    python3 layout.py abs2h      -> print_jobs/abs_asa_2h/ (2-hour split, every job <= 2 h)
    python3 layout.py bambu      -> print_jobs/abs_asa_bambu/ (big pieces, Bambu Lab X1/P1S 256 mm bed)
        job_NN.3mf   all parts of the job placed on the bed (open in PrusaSlicer)
        job_NN.stl   same, single file
        job_NN.png   printable layout sheet
        bed_layouts.pdf   every sheet of the set, A4 landscape
        jobs.txt     summary
        jobs.json    placements (used by the 3-D viewer page)

Packing uses each part's real projected outline. Every part keeps its own
brim free: the brim must stay on the bed and may not touch another part or
its brim. Parts of different materials never share a plate.
"""
import json
import os
import sys
import numpy as np
import trimesh
from shapely.geometry import Polygon, MultiPolygon, box as sbox
from shapely.ops import unary_union
from shapely import affinity
from shapely.prepared import prep
from manifold3d import Manifold, Mesh

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mass_cg

BED_W, BED_D, BED_H = 250.0, 210.0, 210.0
GAP = 1.0           # extra clearance between brims (mm)
TIME_CAP_H = 7.5    # max print time per job (h), from per-part PrusaSlicer times
STEP = 2.5          # placement grid (mm)
EXCL = None         # printer's no-print zone on the plate (shapely polygon), set per printer
MARGIN = 0.0        # clearance kept from the plate edges (mm), set per printer
ROT_STEP = 15       # rotation search step (deg)

SETS = {
    "lwpla": dict(src="stl", out="print_jobs/lwpla", label="LW-PLA set", brim_tall=6.0,
                  density={"LW-PLA": 0.62, "PLA/PETG": 1.24},
                  settings="0.2 mm layers · 1 perimeter (0.6 mm) · Arachne · 10 % gyroid · supports OFF · "
                           "LW-PLA at foaming temperature, reduced flow"),
    "abs": dict(src="abs_asa/stl", out="print_jobs/abs_asa", label="ABS/ASA hybrid set", brim_tall=8.0,
                density={"ABS/ASA": 1.06},
                settings="0.2 mm layers · 1 perimeter (0.45 mm) · Arachne · 10 % gyroid · supports OFF · "
                         "enclosure 35-45 °C · nozzle 250-260 °C · bed 100-110 °C · fan 0-15 % · "
                         "shrinkage comp. 0.5-0.7 %"),
    # 2-hour split (build with SR72_SPLIT=2h SR72_OUT=abs_asa_2h): every job <= 2 h
    "abs2h": dict(src="abs_asa_2h/stl", out="print_jobs/abs_asa_2h", label="ABS/ASA 2-hour set",
                  brim_tall=8.0, density={"ABS/ASA": 1.06}, cap=1.95, info="abs_asa_2h/parts_info.json",
                  settings="0.2 mm layers · 1 perimeter (0.45 mm) · Arachne · 10 % gyroid · supports OFF · "
                           "enclosure 35-45 °C · nozzle 250-260 °C · bed 100-110 °C · fan 0-15 % · "
                           "shrinkage comp. 0.5-0.7 %"),
    # biggest pieces for a Bambu Lab X1/P1S (build with SR72_SPLIT=bambu SR72_OUT=abs_asa_bambu)
    "bambu": dict(src="abs_asa_bambu/stl", out="print_jobs/abs_asa_bambu", label="ABS/ASA hybrid Bambu Lab set",
                  brim_tall=10.0, density={"ABS/ASA": 1.06}, info="abs_asa_bambu/parts_info.json",
                  bed=(256.0, 256.0, 250.0), slicer="Bambu Studio",
                  # Bambu Studio X1/P1S profiles: 250 mm print height, front-left 18 x 28 mm no-print zone
                  exclude=(0.0, 0.0, 18.0, 28.0), margin=2.0, printer="Bambu Lab X1/P1S (256 x 256 mm plate, 250 mm print height)",
                  settings="0.2 mm layers · 1 wall (0.45 mm) · Arachne · 10 % gyroid · supports OFF · "
                           "enclosure closed · nozzle 250-260 °C · bed 100 °C · aux fan off · "
                           "outer wall <= 60 mm/s on tall parts"),
}
DEFAULT_SETS = ("lwpla", "abs")

STANDS_ON = {
    "C2a": "rear face x182", "C2b": "rear face x272", "C3a": "front face x272",
    "C3b": "front face x332", "C3c": "front face x392",
    "C1": "lens face", "C2": "rear face x272", "C3": "front face x272",
    "C4": "front face x452", "R1": "rear face x425", "L1": "rear face x425",
    "R2": "front face x425", "L2": "front face x425", "E_": "inboard end",
    "H1": "split face x272", "H2": "split face x272", "F_": "flat inner face",
    "W_": "front face x420", "S_": "front face x425", "T_": "split face, spine up",
    "M_": "motor face",
}
NICE = {
    "C1_nose_camera": "C1 nose / camera",
    "C2a_battery_bay_front": "C2a battery bay front", "C2b_battery_bay_rear": "C2b battery bay rear",
    "C3a_avionics_bay_front": "C3a avionics bay front", "C3b_avionics_bay_mid": "C3b avionics bay mid",
    "C3c_avionics_bay_rear": "C3c avionics bay rear", "C2_battery_bay": "C2 battery bay",
    "C3_avionics_bay": "C3 avionics bay", "C4_tail_nacelles": "C4 tail + nacelles",
    "R1_outer_front_R": "R1 outer front R", "R2_outer_rear_R": "R2 outer rear R",
    "L1_outer_front_L": "L1 outer front L", "L2_outer_rear_L": "L2 outer rear L",
    "E_elevon_R": "Elevon R", "E_elevon_L": "Elevon L", "H1_hatch_front": "Hatch front",
    "H2_hatch_rear": "Hatch rear", "F_fin_R": "Fin R", "F_fin_L": "Fin L",
    "W_wingtip_saddle_R": "Wing-tip saddle R", "W_wingtip_saddle_L": "Wing-tip saddle L",
    "M_motor_plate_M3_16x16_16x19": "Motor plate (M3)",
    "S_sharklet_root_R": "Sharklet root R", "S_sharklet_root_L": "Sharklet root L",
    "T_sharklet_blade_R": "Sharklet blade R", "T_sharklet_blade_L": "Sharklet blade L",
}


def to_poly(cs):
    """CrossSection -> shapely (even-odd: outer loops minus holes)."""
    geom = None
    for loop in cs.to_polygons():
        p = Polygon(np.asarray(loop)).buffer(0)
        geom = p if geom is None else geom.symmetric_difference(p)
    return geom.buffer(0)


def load_part(path):
    tm = trimesh.load(path)
    m = Manifold(Mesh(vert_properties=np.asarray(tm.vertices, np.float32),
                      tri_verts=np.asarray(tm.faces, np.uint32)))
    proj = to_poly(m.project()).simplify(0.3)
    base = to_poly(m.slice(0.1)).simplify(0.2)
    return tm, proj, base


def material_of(name, set_key):
    if set_key == "lwpla" and name.startswith("M_"):
        return "PLA/PETG"
    return "LW-PLA" if set_key == "lwpla" else "ABS/ASA"


def filled(poly):
    """Outline with interior holes filled (no nesting parts inside hollow modules)."""
    polys = poly.geoms if hasattr(poly, "geoms") else [poly]
    return unary_union([Polygon(p.exterior) for p in polys if p.geom_type == "Polygon"])


def keepout(proj, base, brim):
    """Area this part reserves: its filled outline plus its own outer brim
    plus GAP/2. Nothing is nested inside a hollow module."""
    return unary_union([filled(proj), filled(base).buffer(brim, join_style=1)]).buffer(GAP / 2)


def try_place(ko, placed_union):
    """Bottom-left placement of polygon `ko` (any position) on the bed, at
    the best rotation. Returns (angle, dx, dy) or None."""
    best = None
    pu = prep(placed_union) if placed_union is not None else None
    for ang in range(0, 360, ROT_STEP):
        r = affinity.rotate(ko, ang, origin=(0, 0))
        minx, miny, maxx, maxy = r.bounds
        w, h = maxx - minx, maxy - miny
        if w > BED_W or h > BED_D:
            continue
        if w > BED_W - 2 * MARGIN or h > BED_D - 2 * MARGIN:
            continue
        ys = np.arange(MARGIN, BED_D - MARGIN - h + 1e-6, STEP)
        xs = np.arange(MARGIN, BED_W - MARGIN - w + 1e-6, STEP)
        found = None
        for y in ys:
            if best is not None and y > best[0] + 1e-9:
                break
            for x in xs:
                cand = affinity.translate(r, x - minx, y - miny)
                if pu is None or not pu.intersects(cand):
                    found = (y, x)
                    break
            if found:
                break
        if found and (best is None or (found[0], found[1]) < (best[0], best[1])):
            best = (found[0], found[1], ang, x - minx if False else found[1] - minx, found[0] - miny)
    if best is None:
        return None
    _, _, ang, dx, dy = best
    return ang, dx, dy


def pack(parts, cap=None):
    """First-fit decreasing over plates, each plate capped at TIME_CAP_H of
    print time (per-part times from PrusaSlicer). parts: dicts with 'ko'."""
    cap = cap or TIME_CAP_H
    jobs = []
    for p in sorted(parts, key=lambda q: (-q.get("hours", 0), -q["ko"].area)):
        placed = False
        for job in jobs:
            if job["material"] != p["material"]:
                continue
            if sum(q.get("hours", 0) for q in job["parts"]) + p.get("hours", 0) > cap:
                continue
            union = unary_union([q["ko_placed"] for q in job["parts"]] + ([EXCL] if EXCL is not None else []))
            res = try_place(p["ko"], union)
            if res:
                job["parts"].append(dict(p, place=res, ko_placed=transform_poly(p["ko"], res)))
                placed = True
                break
        if not placed:
            res = try_place(p["ko"], EXCL)
            if res is None:
                raise RuntimeError(f"{p['name']} does not fit the bed")
            jobs.append(dict(material=p["material"],
                             parts=[dict(p, place=res, ko_placed=transform_poly(p["ko"], res))]))
    return jobs


def transform_poly(poly, place):
    ang, dx, dy = place
    return affinity.translate(affinity.rotate(poly, ang, origin=(0, 0)), dx, dy)


def transform_mesh(tm, place):
    ang, dx, dy = place
    T = trimesh.transformations.rotation_matrix(np.radians(ang), [0, 0, 1])
    T[:3, 3] = [dx, dy, 0]
    m = tm.copy()
    m.apply_transform(T)
    return m


# ------------------------------------------------------------------ drawing
def draw_sheet(fig, job, idx, njobs, cfg, set_key):
    import matplotlib.patches as mpatches
    from matplotlib.path import Path as MPath
    ax = fig.add_axes([0.04, 0.12, 0.56, 0.76])
    ax.set_xlim(-12, BED_W + 12)
    ax.set_ylim(-16, BED_D + 10)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.add_patch(mpatches.Rectangle((0, 0), BED_W, BED_D, fc="#f3f4f6", ec="#222", lw=1.2))
    if EXCL is not None:
        ex0, ey0, ex1, ey1 = EXCL.bounds
        ax.add_patch(mpatches.Rectangle((ex0, ey0), ex1 - ex0, ey1 - ey0, fc="#e7b4b4", ec="#a33", lw=0.6,
                                        hatch="///", zorder=1.5))
        ax.text((ex0 + ex1) / 2, ey1 + 3, "no-print", ha="center", fontsize=5.5, color="#a33")
    for gx in range(0, int(BED_W) + 1, 50):
        ax.plot([gx, gx], [0, BED_D], color="#d5d9de", lw=0.5, zorder=0.5)
        ax.text(gx, -5, f"{gx}", ha="center", va="top", fontsize=6, color="#555")
    for gy in range(0, int(BED_D) + 1, 50):
        ax.plot([0, BED_W], [gy, gy], color="#d5d9de", lw=0.5, zorder=0.5)
        ax.text(-3, gy, f"{gy}", ha="right", va="center", fontsize=6, color="#555")
    ax.text(BED_W / 2, -12, "FRONT OF PRINTER  (X →, Y ↑, origin front-left)",
            ha="center", va="top", fontsize=7, color="#333")

    def patch(poly, **kw):
        polys = poly.geoms if hasattr(poly, "geoms") else [poly]
        for p in polys:
            if p.is_empty or p.geom_type != "Polygon":
                continue
            verts, codes = [], []
            for ring in [p.exterior] + list(p.interiors):
                c = np.asarray(ring.coords)
                verts += list(c)
                codes += [MPath.MOVETO] + [MPath.LINETO] * (len(c) - 2) + [MPath.CLOSEPOLY]
            ax.add_patch(mpatches.PathPatch(MPath(verts, codes), **kw))

    for k, p in enumerate(job["parts"], 1):
        pl = p["place"]
        brim_zone = transform_poly(filled(p["base"]).buffer(p["brim"], join_style=1), pl)
        patch(brim_zone, fc="none", ec="#8a8f98", lw=0.6, ls=(0, (3, 2)))
        patch(transform_poly(p["proj"], pl), fc="#c9d6ea", ec="#2b4f8a", lw=0.8)
        patch(transform_poly(p["base"], pl), fc="#1f3b66", ec="#1f3b66", lw=0.4)
        c = transform_poly(p["proj"], pl).representative_point()
        ax.text(c.x, c.y, str(k), ha="center", va="center", fontsize=10, weight="bold",
                color="#b3261e", bbox=dict(boxstyle="circle,pad=0.2", fc="white", ec="#b3261e", lw=0.8))

    fig.text(0.04, 0.95, f"SR-72 UAV · {cfg['label']} · Print job {idx} of {njobs}",
             fontsize=15, weight="bold")
    mats = job["material"]
    hmax = max(p["height"] for p in job["parts"])
    mass = sum(p["mass"] for p in job["parts"])
    fil = sum(p["fil_m"] for p in job["parts"])
    fig.text(0.04, 0.915, f"Material: {mats}{' hybrid' if mats == 'ABS/ASA' else ''}   ·   tallest part {hmax:.0f} mm   ·   "
                          f"≈ {mass:.0f} g / {fil:.1f} m of 1.75 mm filament (parts only, brim excluded)",
             fontsize=9)
    import textwrap
    foot = ("Settings: " + cfg["settings"] + "\n" +
            "Legend: dark = first-layer contact · light = full outline seen from above · dashed = brim area "
            "kept clear. Load job_%02d.3mf in %s for this exact arrangement; use outer-only brims of "
            "the width listed per part." % (idx, cfg.get("slicer", "PrusaSlicer")))
    fig.text(0.04, 0.025, "\n".join(textwrap.fill(t, 150) for t in foot.split("\n")), fontsize=7.2,
             va="bottom", linespacing=1.5)

    tx = fig.add_axes([0.62, 0.12, 0.36, 0.76])
    tx.axis("off")
    rows = [["#", "Part", "Stands on", "H", "Brim", "≈ g", "Centre X,Y / rot"]]
    for k, p in enumerate(job["parts"], 1):
        cx, cy = transform_poly(p["proj"], p["place"]).centroid.coords[0]
        rows.append([str(k), NICE.get(p["name"], p["name"]), p["stands"], f"{p['height']:.0f}",
                     f"{p['brim']:.0f}", f"{p['mass']:.0f}", f"{cx:.0f}, {cy:.0f} / {p['place'][0]}°"])
    tbl = tx.table(cellText=rows, loc="upper left", colWidths=[0.05, 0.3, 0.24, 0.07, 0.08, 0.07, 0.22],
                   cellLoc="left")
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(7)
    tbl.scale(1, 1.5)
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor("#c8cdd4")
        if r == 0:
            cell.set_facecolor("#1f3b66")
            cell.set_text_props(color="white", weight="bold")
    tips = []
    names = [p["name"] for p in job["parts"]]
    if any(n.startswith("C1") for n in names):
        tips.append("C1 stands on its small lens face: keep the full brim, slow first layer.")
    if any(n.startswith(("H1", "H2")) for n in names):
        tips.append("Hatch halves are tall and thin: full brim, no part-cooling on the first 5 mm.")
    if any(n.startswith(("R2", "L2")) for n in names):
        tips.append("R2/L2: the servo pocket has 45-deg end walls (no bridge), print as is.")
    if cfg.get("bed") and any(n.startswith(("C2", "C3")) for n in names):
        tips.append("C2/C3 are 208/248 mm tall thin shells: 10 mm brim, outer wall <= 60 mm/s, "
                    "door and lid closed, no aux fan.")
    if any(n.startswith("S_") for n in names):
        tips.append("Sharklet roots lean outward as they grow (30 deg): full brim, slow outer walls.")
    if any(n.startswith("T_") for n in names):
        tips.append("Sharklet blades stand on their split face and grow along the span; "
                    "the curved-back tip prints as a <= 42 deg overhang.")
    if set_key.startswith("abs") and hmax > 100:
        tips.append("ABS/ASA: close the enclosure and let it heat for 10 min before starting.")
    ytip = 0.88 - 0.033 * (len(rows) + 1)
    fig.text(0.62, ytip, "Notes", fontsize=8.5, weight="bold")
    for i, t in enumerate(tips):
        fig.text(0.62, ytip - 0.03 - 0.045 * i, textwrap.fill("• " + t, 70), fontsize=7.5, va="top")


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    summary_all = {}
    global BED_W, BED_D, BED_H, EXCL, MARGIN
    want = [a for a in sys.argv[1:] if a in SETS] or list(DEFAULT_SETS)
    for set_key in want:
        cfg = SETS[set_key]
        BED_W, BED_D, BED_H = cfg.get("bed", (250.0, 210.0, 210.0))
        EXCL = sbox(*cfg["exclude"]) if cfg.get("exclude") else None
        MARGIN = cfg.get("margin", 0.0)
        info = json.load(open(os.path.join(HERE, cfg["info"]))) if cfg.get("info") else {}
        NICE.update({k: v["label"] for k, v in info.items()})
        src = os.path.join(HERE, cfg["src"])
        out = os.path.join(HERE, cfg["out"])
        os.makedirs(out, exist_ok=True)
        for f in os.listdir(out):
            os.remove(os.path.join(out, f))
        parts = []
        tfile = os.path.join(HERE, cfg["out"] + "_part_times.json")
        times = json.load(open(tfile)) if os.path.exists(tfile) else {}
        names = sorted(f[:-4] for f in os.listdir(src) if f.endswith(".stl"))
        for name in names:
            if name.startswith("M_motor_plate_M2"):
                continue                      # alternative pattern, not part of the default kit
            copies = 2 if name.startswith("M_motor_plate") else 1
            tm, proj, base = load_part(os.path.join(src, name + ".stl"))
            height = tm.bounds[1][2]
            brim = cfg["brim_tall"] if height > 20 else 3.0
            mat = material_of(name, set_key)
            vol = mass_cg.sliced_volume(os.path.join(src, name + ".stl"))      # mm3
            for c in range(copies):
                parts.append(dict(name=name, label=name + (f" #{c+1}" if copies > 1 else ""), tm=tm,
                                  proj=proj, base=base, brim=brim, height=height, material=mat,
                                  stands=(info[name]["stands"] if name in info else
                                          next(v for k, v in STANDS_ON.items() if name.startswith(k))),
                                  mass=vol / 1e3 * cfg["density"][mat],
                                  fil_m=vol / (np.pi * 0.875 ** 2) / 1e3,
                                  hours=times.get(name, 0.0),
                                  ko=keepout(proj, base, brim)))
            print(f"  {set_key}: {name} h={height:.0f} brim={brim}", flush=True)
        jobs = pack(parts, cfg.get("cap"))
        # order: big modules first, small-part plates last
        jobs.sort(key=lambda j: (j["material"] != list(cfg["density"])[0],
                                 -sum(p.get("hours", 0) for p in j["parts"])))
        lines = [f"{cfg['label']}: {len(jobs)} print jobs on a "
                 f"{cfg.get('printer', 'Prusa MK3 (250 x 210 x 210 mm)')}", ""]
        js = []
        with PdfPages(os.path.join(out, "bed_layouts.pdf")) as pdf:
            for i, job in enumerate(jobs, 1):
                # bed-space meshes
                scene = trimesh.Scene()
                meshes = []
                for p in job["parts"]:
                    m = transform_mesh(p["tm"], p["place"])
                    meshes.append(m)
                    scene.add_geometry(m, node_name=p["label"], geom_name=p["label"])
                scene.export(os.path.join(out, f"job_{i:02d}.3mf"))
                trimesh.util.concatenate(meshes).export(os.path.join(out, f"job_{i:02d}.stl"))
                fig = plt.figure(figsize=(11.69, 8.27))
                draw_sheet(fig, job, i, len(jobs), cfg, set_key)
                fig.savefig(os.path.join(out, f"job_{i:02d}.png"), dpi=130)
                pdf.savefig(fig)
                plt.close(fig)
                hmax = max(p["height"] for p in job["parts"])
                mass = sum(p["mass"] for p in job["parts"])
                lines.append(f"Job {i:02d}  [{job['material']}]  tallest {hmax:.0f} mm  ≈{mass:.0f} g  "
                             + (f"≈{sum(p.get('hours', 0) for p in job['parts']):.1f} h" if times else
                                "(slice in " + cfg.get("slicer", "PrusaSlicer") + " for time)"))
                for p in job["parts"]:
                    cx, cy = transform_poly(p["proj"], p["place"]).centroid.coords[0]
                    lines.append(f"    {NICE.get(p['name'], p['name']):28s} on {p['stands']:24s} "
                                 f"h {p['height']:5.1f}  brim {p['brim']:.0f}  ≈{p['mass']:5.1f} g  "
                                 f"centre ({cx:5.1f},{cy:5.1f}) rot {p['place'][0]}°")
                js.append(dict(job=i, material=job["material"], height=hmax, mass=mass,
                               parts=[dict(name=p["name"], label=NICE.get(p["name"], p["name"]),
                                           height=p["height"], brim=p["brim"],
                                           proj=[list(map(list, np.round(np.asarray(g.exterior.coords), 1)))
                                                 for g in getattr(transform_poly(p["proj"], p["place"]), "geoms",
                                                                  [transform_poly(p["proj"], p["place"])])],
                                           base=[list(map(list, np.round(np.asarray(g.exterior.coords), 1)))
                                                 for g in getattr(transform_poly(p["base"], p["place"]), "geoms",
                                                                  [transform_poly(p["base"], p["place"])])
                                                 if g.geom_type == "Polygon"])
                                      for p in job["parts"]]))
        total = sum(j["mass"] for j in js)
        lines += ["", f"Total ≈ {total:.0f} g of filament in parts (add ~5-10 % for brims and purge)."]
        open(os.path.join(out, "jobs.txt"), "w").write("\n".join(lines) + "\n")
        json.dump(js, open(os.path.join(out, "jobs.json"), "w"))
        print("\n".join(lines))
        summary_all[set_key] = js
    return summary_all


if __name__ == "__main__":
    main()

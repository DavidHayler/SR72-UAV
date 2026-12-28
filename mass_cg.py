"""Mass / CG budget from the assembly STLs + typical FPV components.

Printed mass is estimated slicer-style: 2 perimeters (0.9 mm) over the whole
surface + 10 % infill of any remaining solid volume.  Prints the battery
position that puts the CG on the target from aero_check.py.
"""
import glob
import os
import sys
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import geom as g

RHO = {"PLA": 1.24, "LW-PLA (foamed)": 0.62, "ABS/ASA": 1.06}
PERIM = 0.9          # mm, 2 perimeters
INFILL = 0.10
X_NP, MAC = 295.0, 374.0   # from aero_check.py
X_CG_TARGET = X_NP - 0.09 * MAC   # 9 % static margin -> 261 mm

# (name, mass g, x mm) typical parts for this airframe
MATERIAL = os.environ.get("SR72_MATERIAL", "abs")
VTX_X, ESC_X, BATT_FRONT = (247, 190, 71) if MATERIAL == "abs" else (70, 320, 96)
CAMERA = os.environ.get("SR72_CAM", "lite")
VIDEO = ([("Walksnail Avatar HD Pro camera", 10, 33),
          ("Walksnail Avatar HD VTX (+heatsink)", 30, VTX_X),
          ("VTX antenna", 5, 466)] if CAMERA == "pro" else
         [("Walksnail Ascent Lite camera + 90 mm cable (est.)", 5, 27),
          ("Walksnail Ascent Lite VTX (6 g) + antenna (est.)", 10, 52)])
if CAMERA == "lite":
    ESC_X = 115   # Bambu set: ESCs beside the front of the battery (x 100-130)
COMPONENTS = VIDEO + [
    ("Flight controller (wing FC)", 9, 305),
    ("ELRS receiver", 2, 325),
    ("2 x ESC 30-35 A", 24, ESC_X),
    ("2 x 2207 motor", 66, 566),
    ("2 x 5.1in prop + nut", 10, 584),
    ("2 x 9 g servo + pushrods", 22, 420),
    ("Wiring, XT60, connectors", 30, 240),
    ("2 x 6 mm carbon spar (250 mm)", 22, 372),
    ("8 x magnet, glue, tape", 15, 300),
    ("2 x 3 mm carbon rear spar (261 mm)", 3, 444),
    ("2 x 3 mm carbon sharklet tube (80 mm)", 1, 545),
]


def sliced_volume(stl_path, layer=0.3):
    """Slicer-style printed volume of a print-oriented STL: per layer, the
    material within PERIM of the outline (perimeters, or the whole wall where
    it is thinner) plus INFILL x the area deeper than that."""
    from manifold3d import Manifold, Mesh, JoinType
    tm = trimesh.load(stl_path)
    m = Manifold(Mesh(vert_properties=np.asarray(tm.vertices, np.float32),
                      tri_verts=np.asarray(tm.faces, np.uint32)))
    top = m.bounding_box()[5]
    vol = 0.0
    z = layer / 2
    while z < top:
        cs = m.slice(z)
        a = cs.area()
        core = cs.offset(-PERIM, JoinType.Miter).area()
        vol += (a - core + INFILL * core) * layer
        z += layer
    return vol


def printed_volume(tm):
    V = abs(tm.volume)
    A = tm.area
    shell = min(V, 0.5 * A * PERIM)
    return shell + INFILL * max(0.0, V - shell)


def airframe_parts(root):
    """(name, printed cm3, x_cg) for every part of one aircraft. Printed volume
    is sliced from the print-oriented STL; the CG comes from the assembly STL."""
    parts = []
    for f in sorted(glob.glob(os.path.join(root, "assembly", "*.stl"))):
        name = os.path.basename(f)[:-4]
        src = "M_motor_plate_M3_16x16_16x19" if name.startswith("M_motor_plate") else name
        pv = sliced_volume(os.path.join(root, "stl", src + ".stl"))
        parts.append((name, pv / 1e3, trimesh.load(f).center_mass[0]))
    return parts


def main(batt_mass=None):
    parts = airframe_parts(os.environ.get("SR72_OUT", os.path.join(HERE, "abs_asa_bambu")))
    out = []
    for mat, rho in RHO.items():
        m_air = sum(v * rho for _, v, _ in parts)
        mx_air = sum(v * rho * x for _, v, x in parts)
        m_c = sum(m for _, m, _ in COMPONENTS)
        mx_c = sum(m * x for _, m, x in COMPONENTS)
        out.append(f"\n=== {mat}: printed airframe {m_air:.0f} g (CG x={mx_air/m_air:.0f} mm), "
                   f"components {m_c:.0f} g")
        for bm in ([batt_mass] if batt_mass else [250, 330, 450]):
            xb = (X_CG_TARGET * (m_air + m_c + bm) - mx_air - mx_c) / bm
            auw = m_air + m_c + bm
            out.append(f"  battery {bm:3.0f} g -> centre it at x = {xb:5.0f} mm  "
                       f"| AUW {auw:4.0f} g  wing loading {auw/14.92:4.0f} g/dm2")
    lines = ["Printed parts (aircraft frame):"]
    for n, v, x in parts:
        lines.append(f"  {n:28s} {v:6.1f} cm3 printed  ({v*1.24:5.1f} g PLA)  x_cg {x:6.1f}")
    print("\n".join(lines + out))
    return "\n".join(lines + out)


if __name__ == "__main__":
    txt = main()
    with open(os.path.join(HERE, "mass_cg_report.txt"), "w") as f:
        f.write(txt + "\n")

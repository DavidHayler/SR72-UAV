"""Packs decimated assembly meshes + component placeholders into viewer/data.js
and writes viewer/index.html (three.js viewer with explode slider)."""
import base64
import glob
import json
import os
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
MATERIAL = os.environ.get("SR72_MATERIAL", "abs")
SRC = os.path.join(HERE, os.environ.get("SR72_VIEW_SRC", "abs_asa_bambu")) if MATERIAL == "abs" else HERE
OUT = os.path.join(HERE, "viewer")
os.makedirs(OUT, exist_ok=True)

COL = {"C": "#3d4654", "R": "#4a5566", "L": "#4a5566", "E": "#c0392b", "H": "#2f80ed",
       "F": "#56606e", "M": "#e0a030", "W": "#8a6fd1", "S": "#4f5b6b", "T": "#4f5b6b"}
EXPLODE = {
    "C1_nose_camera": (-60, 0, 0),
    "C2a_battery_bay_front": (-40, 0, 0), "C2b_battery_bay_rear": (-15, 0, 0),
    "C3a_avionics_bay_front": (15, 0, 0), "C3b_avionics_bay_mid": (35, 0, 0),
    "C3c_avionics_bay_rear": (55, 0, 0), "C2_battery_bay": (-25, 0, 0), "C3_avionics_bay": (25, 0, 0),
    "C4_tail_nacelles": (80, 0, 0), "C3_avionics_tail": (45, 0, 0), "R1_outer_front_R": (-10, 70, 0), "R2_outer_rear_R": (30, 70, 0),
    "L1_outer_front_L": (-10, -70, 0), "L2_outer_rear_L": (30, -70, 0),
    "E_elevon_R": (60, 100, -10), "E_elevon_L": (60, -100, -10),
    "H1_hatch_front": (-10, 0, 70), "H2_hatch_rear": (20, 0, 70),
    "F_fin_R": (40, 120, 20), "F_fin_L": (40, -120, 20),
    "M_motor_plate_R": (90, 0, 0), "M_motor_plate_L": (90, 0, 0),
    "S_sharklet_root_R": (30, 100, 10), "S_sharklet_root_L": (30, -100, 10),
    "T_sharklet_blade_R": (45, 130, 45), "T_sharklet_blade_L": (45, -130, 45),
}


def pack(tm, target_faces):
    if len(tm.faces) > target_faces:
        tm = tm.simplify_quadric_decimation(face_count=target_faces)
    tm.merge_vertices()
    v = np.asarray(tm.vertices, np.float32)
    f = np.asarray(tm.faces, np.uint32)
    return v, f


def comp_meshes():
    """Placeholder electronics in aircraft coordinates."""
    T = trimesh.creation
    def bx(x0, x1, y0, y1, z0, z1):
        m = T.box(extents=[x1 - x0, y1 - y0, z1 - z0])
        m.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
        return m

    def cylx(x0, x1, y, z, r, sec=40):
        m = T.cylinder(radius=r, height=x1 - x0, sections=sec)
        m.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
        m.apply_translation([(x0 + x1) / 2, y, z])
        return m
    c = {}
    if MATERIAL == "abs":   # battery forward under the nose skin, VTX behind it
        c["Battery 4S 150x48x36"] = (bx(71, 221, -24, 24, -13, 23), "#1f6fd1")
        c["VTX (Walksnail)"] = (bx(229, 265, -18, 18, -9, 3), "#d64545")
    else:
        c["Battery 4S 150x48x36"] = (bx(95, 245, -24, 24, -13, 23), "#1f6fd1")
        c["VTX (Walksnail)"] = (bx(52, 88, -18, 18, -8, 6), "#d64545")
    c["Flight controller"] = (bx(287, 323, -18, 18, 5, 10), "#2fa84f")      # on soft mounts on the raised deck (top z = 0)
    ex = (175, 205) if MATERIAL == "abs" else (310, 340)
    c["ESCs"] = (trimesh.util.concatenate([bx(ex[0], ex[1], 26, 38, -12, -4), bx(ex[0], ex[1], -38, -26, -12, -4)]), "#e6b91e")
    c["Receiver (ELRS)"] = (bx(326, 340, -8, 8, 0.5, 6.5), "#8e44ad")
    if SRC.rstrip("/").endswith("bambu"):   # Walksnail Ascent Lite: VTX on posts right behind the camera
        c["VTX (Walksnail)"] = (bx(48.5, 52, -15.25, 15.25, -9.25, 21.25), "#d64545")
        c["Camera"] = (bx(18, 33, -7, 7, -1, 13), "#8e44ad")
        c["ESCs"] = (trimesh.util.concatenate([bx(100, 130, 25, 37, -4, 4), bx(100, 130, -37, -25, -4, 4)]), "#e6b91e")
    else:
        c["Camera"] = (trimesh.util.concatenate([bx(21, 43, -9.5, 9.5, -3.5, 15.5), cylx(12, 21, 0, 6, 7)]), "#8e44ad")
    mot = []
    for s in (1, -1):
        mot.append(cylx(552, 582, s * 80, 14, 14))
    c["Motors 2207"] = (trimesh.util.concatenate(mot), "#b87333")
    props = []
    for s in (1, -1):
        props.append(cylx(584, 586, s * 80, 14, 65, 72))
    c["Prop discs 5.1in"] = (trimesh.util.concatenate(props), "#9aa5b1")
    sp = []
    for s in (1, -1):
        a = np.array([280, 45 * s, 4.0]); b = np.array([462, 212 * s, 1.5])
        m = T.cylinder(radius=3, segment=[a, b], sections=16)
        sp.append(m)
    c["Carbon spars 6 mm"] = (trimesh.util.concatenate(sp), "#111111")
    tj = json.load(open(os.path.join(SRC, "tubes.json")))
    tb = []
    for a, b in tj["rear_spars"]:
        tb.append(T.cylinder(radius=1.5, segment=[np.array(a), np.array(b)], sections=12))
    for a, b in tj["winglet_tubes"]:
        tb.append(T.cylinder(radius=1.5, segment=[np.array(a), np.array(b)], sections=12))
    c["Carbon tubes 3 mm"] = (trimesh.util.concatenate(tb), "#111111")
    sv = [bx(405, 438, s * 150 - 12, s * 150 + 12, -10, 2) for s in (1, -1)]
    c["Servos (9 g)"] = (trimesh.util.concatenate(sv), "#2c3e50")
    return c


def main():
    parts = []
    blobs = []
    off = 0
    for f in sorted(glob.glob(os.path.join(SRC, "assembly", "*.stl"))):
        name = os.path.basename(f)[:-4]
        tm = trimesh.load(f)
        v, fc = pack(tm, 70000 if name.startswith("C3") else 30000 if name.startswith("C") else 14000)
        parts.append(dict(name=name, kind="part", color=COL[name[0]],
                          explode=EXPLODE.get(name, (0, 0, 0)), nv=len(v), nf=len(fc)))
        blobs += [v.tobytes(), fc.tobytes()]
    for name, (tm, color) in comp_meshes().items():
        v, fc = pack(tm, 4000)
        parts.append(dict(name=name, kind="component", color=color, explode=(0, 0, 0),
                          nv=len(v), nf=len(fc)))
        blobs += [v.tobytes(), fc.tobytes()]
    data = b"".join(blobs)
    b64 = base64.b64encode(data).decode()
    with open(os.path.join(OUT, "data.js"), "w") as fh:
        fh.write("window.UAV_PARTS=" + json.dumps(parts) + ";\n")
        fh.write("window.UAV_BLOB='" + b64 + "';\n")
    print(len(parts), "meshes", round(len(b64) / 1e6, 2), "MB base64")


if __name__ == "__main__":
    main()

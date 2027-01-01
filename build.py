"""
Builds every printable module of the SR-72-inspired lifting-body FPV UAV.

    python3 build.py            -> stl/  (print-oriented, ready to slice)
                                   assembly/ (aircraft coordinates, for preview)
                                   build_report.txt

Aircraft frame: x aft from the nose tip, y to the right wing, z up (mm).
"""
import os
import json
import numpy as np
import trimesh
from shapely.geometry import Polygon, Point, LineString, box as sbox
from shapely.ops import unary_union
from manifold3d import Manifold, CrossSection, Mesh

import geom as g
import skin

# default output is a scratch folder: abs_asa_bambu/ also carries hand edits that
# build.py does not make (hooked front hatch, C2/C3 joint doublers, loose-bit cleanup,
# and from 1 Jan 2027: a 45-deg brace near the L2/R2 tip and sub-line-width scraps
# removed at the C2/C3 hatch edges, found with tools/bambu_support_check.py)
OUT_DIR = os.environ.get("SR72_OUT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_out"))
# ------------------------------------------------------------- material
# SR72_MATERIAL=lwpla   foamed LW-PLA, 2 x 0.4 perimeters            (default)
# SR72_MATERIAL=abs     ABS/ASA hybrid (solid, 1.06 g/cm3): one 0.6 mm
#                       perimeter, lighter internal structure, extra hole
#                       clearance for ~0.6 % shrink.
MATERIAL = os.environ.get("SR72_MATERIAL", "abs")
PROFILES = {
    "lwpla": dict(WALL=0.6, FLANGE=6.0, BED_FL=3.0, LEDGE_W=6.0, LEDGE_D=3.5, FIN_MAX=2.0, HOLE=0.0,
                  RIB_T=0.6, RIB_H=2.5, FIN_PLATE=0.8),
    "abs":   dict(WALL=0.45, FLANGE=4.0, BED_FL=2.0, LEDGE_W=4.5, LEDGE_D=3.3, FIN_MAX=1.4, HOLE=0.1,
                  RIB_T=0.6, RIB_H=2.5, FIN_PLATE=0.6),
}
PRO = PROFILES[MATERIAL]
WALL = float(os.environ.get("SR72_WALL", PRO["WALL"]))   # skin thickness (mm)
FLANGE = PRO["FLANGE"]  # glue-flange width measured in from the skin
HOLE = PRO["HOLE"]      # extra radial clearance on holes/pockets (shrinkage)
BIG = 1000.0

# ------------------------------------------------------------------ hardware
SPAR_D = 6.0            # carbon tube/rod, 2 off, ~250 mm each
SPAR_CLR = 0.25 + PROFILES[os.environ.get("SR72_MATERIAL", "lwpla")]["HOLE"]
SPAR_A = (280.0, 45.0)  # (x, y) inboard end  (inside module C3)
SPAR_B = (462.0, 212.0)  # outboard end        (inside module OR)

# 3 mm carbon tube reinforcement
TUBE_D = 3.0            # 3 mm OD carbon tube (rear spars + fin spars)
TUBE_CLR = 0.2
REAR_TIP_X = 536.0      # rear spar exits the wing-tip face here (x)
REAR_SLOPE = 1.05       # dx/dy  -> 43.6 deg from the print axis (support-free)
REAR_Y0 = 50.0          # inboard (blind) end inside C3

# wing-tip saddle: tip cap + fin-root doubler + skin wrap, printed chordwise
# A350-style sharklet winglet: the tip airfoil continues through a smooth
# bend into a swept, tapered, canted blade. Printed chordwise (x up) so the
# whole curved bend lies inside each layer (no support, layers run round the
# bend). Its root wraps 12 mm over the wing skin.
SHK_R = 24.0            # bend radius of the spine (mm)
SHK_CANT = 80.0         # final cant (deg from horizontal)
SHK_L = 52.0            # straight blade length after the bend
SHK_SWEEP = 55.0        # leading-edge sweep at the root (deg) ...
SHK_SWEEP_TIP = 75.0    # ... increasing to this at the tip: the edge curves back
SHK_TE_TIP = 42.0       # blade trailing edge sweeps back from 0 to this at the tip (deg)
SHK_ROUND = 0.72        # fraction of the spine where the rounded point begins
SHK_SPLIT = 2.0         # blade / root split, this far past the end of the bend (mm)
SHK_TCR = 0.8           # tip t/c relative to the wing tip section
SHK_TUBE_U = 0.22       # 3 mm blade tube at 22 % chord (keeps it <= 45 deg in print)
WRAP_T = 0.6            # skin wrap thickness
WRAP_W = 12.0           # wrap length inboard from the tip
SAD_X0 = 425.0          # sharklet bed face; the bit ahead of it joins R1 / L1

# biomimetic geodesic skin lattice (bird-bone trabeculae / geodetic airframe):
# diagonal ribs on the inner skin at +-LAT_ANG to the chord = to the print axis,
# so every rib is a <= 35 deg overhang in the x-up printed modules
LAT_ANG = 35.0
LAT_PITCH = 36.0        # perpendicular rib spacing (mm)

CAM_W = 19.0            # Walksnail Avatar HD Pro camera body (19 x 19 mm)
CAM_DEPTH = 22.0        # body depth behind the lens mount
LENS_D = 14.5           # lens barrel clearance bore
X_NOSE = 12.0           # nose truncated here -> lens sits flush in the nose
CAM_FACE_X = 21.0       # front face of the camera body
CAM_Z = 6.0             # lens axis height (on the nose camber line)
CAM_SCREW_DX = 7.0      # M2 side screws, behind camera face

MAG_D, MAG_H = 5.0, 2.0  # 5 x 2 mm neodymium disc magnets (8 off)

SERVO = dict(y=152.0, W=25.0, depth=13.0, clear=0.4)   # 9 g class, lying flat: 23 x 12 x 24 mm body

BATT_RAIL_X = (96.0, 268.0)
BATT_RAIL_Y = (-17.0, 0.0, 17.0)
BATT_FLOOR_Z = -13.0
STRAP_X = (135.0, 230.0)

DECK_X = (282.0, 340.0)
DECK_Y = 22.0
DECK_Z = 0.0            # top face of the flight-controller deck: raised so the
                        # FC sits ~13 mm under the rear hatch skin (lift the hatch
                        # and the board, its USB port and plugs are right there)
FC_X = 305.0
VTX_DECK_X = (50.0, 89.0)     # VTX sits right behind the camera (short MIPI cable)
VTX_X = 69.5
VTX_DECK_Z = -8.0

# hatch outline (plan view): 45-deg pointed ends => no support anywhere
HATCH_P = Polygon([(70, 0), (100, 30), (330, 30), (360, 0), (330, -30), (100, -30)])
HATCH_ZCUT = 8.0
HATCH_SPLIT_X = 272.0
MAG_Y = 26.5            # magnets sit just outside the 48 mm battery width
MAGNETS = [(110, MAG_Y), (110, -MAG_Y), (258, MAG_Y), (258, -MAG_Y),
           (286, MAG_Y), (286, -MAG_Y), (318, MAG_Y), (318, -MAG_Y)]
BATT_CLEAR_Y = 24.4     # nothing from the hatch ledge hangs inside |y| < this

# ABS/ASA is ~70 % heavier than foamed LW-PLA, so the heavy items move forward:
# battery 28 mm further forward (it slides under the nose skin), VTX behind it.
BATT_LEN, BATT_W, BATT_H = 150.0, 48.0, 36.0
if MATERIAL == "abs":
    BATT_RAIL_X = (70.0, 224.0)
    STRAP_X = (112.0, 205.0)     # both clear of the joint flanges (x = 92 flange zone ends at 98)
    VTX_DECK_X = (228.0, 266.0)
    VTX_X = 247.0
    VTX_DECK_Z = -9.0

NAC_ZC = 14.0           # motor thrust-line height
FW_T = 3.0              # firewall thickness (solid, + 45-deg cone behind)
MOTOR_PLATE_T = 4.0
MOTOR_PLATE_ATTACH_R = 15.6
ANTENNA_XY = (466.0, 0.0)


# ------------------------------------------------------------- split mode
# SR72_SPLIT=2h: every piece and every print job <= 2 h on a Prusa MK3
# (cut positions from plan_cuts.py, calibrated to PrusaSlicer times).
# Every joint gets a glue flange on BOTH faces: a flat flange where the face
# is a piece's bed face, a 45-deg stepped flange where it is a top face.
SPLIT = os.environ.get("SR72_SPLIT", "bambu")
SPLIT_2H = dict(
    centre=[63, 92, 117, 141, 162, 182, 200, 216, 231, 245, 258, 272, 284, 294, 305, 315,
            326, 338, 351, 363, 376, 389, 403, 418, 433, 449, 466, 482, 498, 514, 530],
    outer=[338, 374, 401, 425, 445, 467, 493],
    shark=500.0,
)
# SR72_SPLIT=bambu: biggest pieces for a Bambu Lab X1/P1S (256 x 256 x 256 mm),
# no print-time limit. The centre body (x 12-548) needs three pieces; the
# 92-300 piece stands on its rear face (nose up), the rest as in the 7.5 h set.
SPLIT_BAMBU = dict(
    centre=[92, 300], outer=[425], shark=None, rear_until=300.0,
    centre_names=["C1_nose_camera", "C2_battery_bay", "C3_avionics_tail"],
    outer_names=["outer_front", "outer_rear"],
)
SPLIT_PLANS = {"2h": SPLIT_2H, "bambu": SPLIT_BAMBU}
PLAN = SPLIT_PLANS.get(SPLIT)
BED = ((256.0, 256.0), 256.0) if SPLIT == "bambu" else ((250.0, 210.0), 210.0)
BED_NAME = "Bambu X1/P1S" if SPLIT == "bambu" else "MK3"

# Camera / VTX: "pro" = Walksnail Avatar HD Pro kit (VTX behind the battery,
# long camera cable); "lite" = Walksnail Ascent Lite kit (camera 12 x 14 x 15 mm,
# VTX 30.5 x 30.5 x 3.5 mm on 25 x 25 M2, 90 mm camera cable) -> the VTX sits on
# four standoffs right behind the camera, in the nose (C1).
CAMERA = os.environ.get("SR72_CAM", "lite" if SPLIT == "bambu" else "pro")
LITE = dict(
    cam=14.0,          # square pocket fits the 12 x 14 mm body either way up
    clr=0.25,          # per side, plus HOLE
    block_x=40.5,      # solid nose block (camera walls + VTX mounting face) ends here
    screw_x=28.0,      # M2 clamp screw from below, into the camera body
    vtx_pitch=25.0, boss_l=8.0, boss_r=2.5, pilot_r=0.8,
    ant_x=58.0, ant_r=3.0,   # antenna exit, top centreline, ahead of the hatch
    comp_x0=58.0,      # ballast compartment starts behind the VTX
)
if CAMERA == "lite":
    X_NOSE = 18.0      # the nose is only wide enough for a 14 mm body from x ~ 18
if SPLIT == "2h":
    # keep features clear of the extra cuts: each sits mid-piece
    MAGNETS = [(104.5, MAG_Y), (104.5, -MAG_Y), (265, MAG_Y), (265, -MAG_Y),
               (278, MAG_Y), (278, -MAG_Y), (320.5, MAG_Y), (320.5, -MAG_Y)]
    if MATERIAL == "abs":
        STRAP_X = (110.0, 190.0)      # strap tunnels cut through rails + flanges (skin kept)
    ANTENNA_XY = (474.0, 0.0)


def split_segments(cuts, front_rule):
    """[(x0, x1, bed_x, up)] for the pieces between successive cuts.
    front_rule(x0, x1) -> (bed_x, up) says which face each piece stands on."""
    edges = [-BIG] + sorted(cuts) + [BIG]
    return [(a, b_) + front_rule(a, b_) for a, b_ in zip(edges[:-1], edges[1:])]


def centre_rule(a, b_):
    if b_ <= 92.0 + 1e-6:                 # nose pieces print nose-down, growing aft
        return (X_NOSE if a <= -BIG + 1 else a), +1
    if b_ <= (PLAN or {}).get("rear_until", 272.0) + 1e-6:   # converge toward the nose: stand on the rear face
        return b_, -1
    return a, +1                          # aft of max thickness: stand on the front face


def outer_rule(a, b_):
    return (b_, -1) if b_ <= OUTER_CUT_X + 1e-6 else (a, +1)


# ================================================================== helpers
def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cs_from_shapely(poly):
    polys = poly.geoms if hasattr(poly, "geoms") else [poly]
    loops = []
    for p in polys:
        if p.is_empty:
            continue
        ext = np.array(p.exterior.coords)[:-1]
        if Polygon(ext).exterior.is_ccw is False:
            ext = ext[::-1]
        loops.append(ext)
        for h in p.interiors:
            hh = np.array(h.coords)[:-1]
            if Polygon(hh).exterior.is_ccw:
                hh = hh[::-1]
            loops.append(hh)
    return CrossSection(loops)


def prism_xy(poly, z0, z1):
    if poly.is_empty:
        raise ValueError("empty polygon")
    return Manifold.extrude(cs_from_shapely(poly), z1 - z0).translate([0, 0, z0])


def prism_xz(poly_xz, y0, y1):
    """polygon in the (x, z) plane extruded between y0 and y1."""
    poly = poly_xz if hasattr(poly_xz, "exterior") else Polygon(poly_xz)
    m = Manifold.extrude(cs_from_shapely(poly), y1 - y0)
    return m.rotate([90, 0, 0]).translate([0, y1, 0])


def cyl(p0, p1, r, seg=48):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    L = np.linalg.norm(d)
    z = d / L
    a = np.array([1.0, 0, 0]) if abs(z[0]) < 0.9 else np.array([0, 1.0, 0])
    x = np.cross(a, z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    M = np.c_[x, y, z, p0]          # 3x4 column-major affine
    return Manifold.cylinder(L, r, r, seg).transform(M)


def hull(points):
    return Manifold.hull_points(np.asarray(points, float))


def union(ms):
    ms = [m for m in ms if m is not None and not m.is_empty()]
    return Manifold.batch_boolean(ms, __import__("manifold3d").OpType.Add) if ms else Manifold()


def mirror_y(m):
    return m.mirror([0, 1, 0])


def zs(x, y, which):
    return float(g.surf_z(x, y, which))


# ================================================================== nacelles
def nacelle_profile(r_off=0.0, cone=False):
    """(r, s) profile; s = 0 at nacelle nose, s = L at firewall face."""
    L, R = g.NACELLE_LEN, g.NACELLE_R
    L1 = 0.8 * L
    s = np.linspace(0, L, 80)
    r = np.where(s < L1, R * (2 * (s / L1) - (s / L1) ** 2), R) - r_off
    if cone:  # cavity closes at 45 deg in front of the solid firewall
        r = np.minimum(r, (L - FW_T) - s)
    r = np.clip(r, 0, None)
    keep = r > 0.05
    s, r = s[keep], r[keep]
    pts = [(0.0, s[0])] + list(zip(r, s)) + [(0.0, s[-1])]
    return pts


def nacelle_solid(r_off=0.0, cone=False):
    pts = nacelle_profile(r_off, cone)
    m = Manifold.revolve(CrossSection([np.array(pts)]), 72)   # axis -> z
    m = m.rotate([0, 90, 0])                                  # z -> x
    x0 = g.FIREWALL_X - g.NACELLE_LEN
    parts = [m.translate([x0, sy * g.MOTOR_Y, NAC_ZC]) for sy in (1, -1)]
    return union(parts)


# ================================================================== airframe
def build():
    rep = {}
    O = skin.outer()
    OUT = O
    CLOSE = union([firewall_closure(sy) for sy in (1, -1)])
    I = lambda t: skin.inner(t)
    cav = lambda t: I(t) - CLOSE
    TG = lambda k: round(WALL + 0.1 + 0.2 * k, 2)   # shared offset grid (0.2 mm = 1 layer)

    def tapered_ribs(lat, excl, depth, z0=-80, z1=80):
        """Ribs (planform `lat`) hugging the skin, `depth` deep, whose depth
        ramps from 0 at the edge of `excl` to full over `depth` mm (45 deg).
        Square rib ends at a cut-out hang in mid-air; tapered ones don't."""
        st = 0.2
        n = int(np.ceil((depth - 0.1) / st))
        out = []
        full = lat.difference(excl.buffer(n * st, join_style=2))
        if not full.is_empty and full.area > 1e-3:
            out.append(prism_xy(full, z0, z1) ^ (I(WALL - 0.05) - I(round(WALL + depth, 2))))
        for k in range(n):
            ring = lat.intersection(excl.buffer((k + 1) * st, join_style=2).difference(
                excl.buffer(k * st, join_style=2)))
            if ring.is_empty or ring.area < 1e-3:
                continue
            out.append(prism_xy(ring, z0, z1) ^ (I(WALL - 0.05) - I(TG(k))))
        return union(out)

    hull_m = OUT - cav(WALL)

    adds, subs = [], []

    # -------------------------------------------------- glue flanges
    # chordwise joints of the centre body (|y| <= 110) and outer wing
    def strap_tunnel(xs, ya, yb):
        """Velcro-strap tunnel under the battery floor with pointed (45 deg)
        ends: every part prints standing on an x face, so flat tunnel ends
        would be ceilings."""
        z0, z1 = BATT_FLOOR_Z - 4.5, BATT_FLOOR_Z - 2.0
        h, zm = 1.8 * (z1 - z0) / 2, (z0 + z1) / 2   # ends 30 deg from the print axis
        return prism_xz([(xs - 12, zm), (xs - 12 + h, z0), (xs + 12 - h, z0), (xs + 12, zm),
                         (xs + 12 - h, z1), (xs - 12 + h, z1)], ya, yb)

    def bed_flange(X, direction, region):
        """flat 3 mm flange on a bed face (prints as first layers)."""
        bt = PRO["BED_FL"]
        x0, x1 = (X, X + bt) if direction > 0 else (X - bt, X)
        return (OUT - cav(FLANGE)) ^ (box(x0, x1, -BIG, BIG, -BIG, BIG) ^ region)

    def top_flange(X, direction, region, L=6.0, dz=0.1, grow=0.08):
        """Glue flange on a top face, built layer by layer from the bottom up
        so that no layer sticks out more than `grow` per `dz` past the layer
        below it (about 39 deg from vertical, measured in the print frame).
        Where the skin itself already leans in (a narrowing nose printed nose
        up) the flange simply comes out thinner instead of overhanging."""
        from manifold3d import CrossSection, JoinType
        x0, x1 = sorted((X, X + direction * L))
        slab = box(x0, x1, -BIG, BIG, -BIG, BIG) ^ region
        allowed = (OUT - cav(FLANGE)) ^ slab
        # under the hatch the skin is cut away (1.1 mm deep): a flange there
        # would hang from nothing, so it is not grown from there
        base = ((OUT - cav(WALL - 0.05)) ^ slab) - (prism_xy(HATCH_P.buffer(0.5, join_style=2), HATCH_ZCUT, 200)
                                                     ^ (OUT - I(1.1)))
        if PLAN:   # nor from where a strap tunnel cuts through it
            for sx in STRAP_X:
                base = base - strap_tunnel(sx, -BATT_W / 2 - 4, BATT_W / 2 + 4)
        rot, unrot = ([0, 90, 0], [0, -90, 0]) if direction > 0 else ([0, -90, 0], [0, 90, 0])
        A, Bm = allowed.rotate(rot), base.rotate(rot)
        zt = A.bounding_box()[5]
        n = int(round(L / dz))
        prev = None
        layers = []
        for j in range(n):
            zc = zt - L + (j + 0.5) * dz
            a, b = A.slice(zc), Bm.slice(zc)
            lay = b if prev is None else (b + (a ^ prev.offset(grow, JoinType.Miter, 2.0)))
            lay = lay.simplify(0.01)
            if not lay.is_empty():
                layers.append(Manifold.extrude(lay, dz).translate([0, 0, zc - dz / 2]))
            prev = lay
        return union(layers).rotate(unrot) ^ OUT

    CEN = box(-BIG, BIG, -g.Y_JOINT, g.Y_JOINT, -BIG, BIG)
    OUTR = box(-BIG, BIG, g.Y_JOINT, BIG, -BIG, BIG) + box(-BIG, BIG, -BIG, -g.Y_JOINT, -BIG, BIG)
    X1, X2, X3 = g.X_CUTS
    XO = OUTER_CUT_X
    no_hatch = prism_xy(HATCH_P.buffer(1.5, join_style=2), HATCH_ZCUT - 4, 200)
    if PLAN:
        for cuts, rule, region, is_centre in ((PLAN["centre"], centre_rule, CEN, True),
                                              (PLAN["outer"], outer_rule, OUTR, False)):
            segs = split_segments(cuts, rule)
            for i, x in enumerate(sorted(cuts)):
                A_, B_ = segs[i], segs[i + 1]
                fa = bed_flange(x, -1, region) if abs(A_[2] - x) < 1e-6 else top_flange(x, -1, region)
                fb = bed_flange(x, +1, region) if abs(B_[2] - x) < 1e-6 else top_flange(x, +1, region)
                if is_centre and 92.0 < x < 360.0 and x != 272.0:   # keep the battery window open
                    fa, fb = fa - no_hatch, fb - no_hatch
                adds += [fa, fb]
    else:
      adds += [top_flange(X1, -1, CEN),           # C1 top (prints nose-down)
             top_flange(X1, +1, CEN),           # C2 top (front face)
             bed_flange(X2, -1, CEN),           # C2 bed
             bed_flange(X2, +1, CEN),           # C3 bed
             top_flange(X3, -1, CEN),           # C3 top
             bed_flange(X3, +1, CEN),           # C4 bed
             bed_flange(XO, -1, OUTR),          # OF bed
             bed_flange(XO, +1, OUTR)]          # OR bed
      # extra joints: no flange under the hatch opening at x 182 (keeps the
      # battery window open; the hatch spans it), 45-deg stepped top faces
      adds += [bed_flange(C2_SPLIT_X, -1, CEN) - no_hatch,     # C2a bed (prints nose-up)
             top_flange(C2_SPLIT_X, +1, CEN) - no_hatch,     # C2b top
             top_flange(C3_SPLITS[0], -1, CEN) - no_hatch,   # C3a top
             bed_flange(C3_SPLITS[0], +1, CEN) - no_hatch,   # C3b bed
             top_flange(C3_SPLITS[1], -1, CEN),              # C3b top
             bed_flange(C3_SPLITS[1], +1, CEN)]              # C3c bed
    # spanwise joint y = +-110: both sides print it vertical -> plain rings
    for sy in (1, -1):
        for a, b in [(g.Y_JOINT - 1.6, g.Y_JOINT), (g.Y_JOINT, g.Y_JOINT + 1.6)]:
            ya, yb = sorted((sy * a, sy * b))
            adds.append((OUT - cav(FLANGE)) ^ box(-BIG, BIG, ya, yb, -BIG, BIG))

    # -------------------------------------------------- nose camera housing
    if CAMERA == "lite":
        # Ascent Lite: square pocket from the nose face through the solid nose
        # block (open at the back, camera slides in from behind until the lens
        # is flush), M2 clamp screw from below, VTX on four standoffs on the
        # block's rear face (pillars grow straight up in print: no support)
        L_ = LITE
        bx_ = L_["block_x"]
        adds.append(OUT ^ box(-BIG, bx_, -BIG, BIG, -BIG, BIG))
        hb = L_["cam"] / 2 + L_["clr"] + HOLE
        subs += [box(-BIG, X_NOSE, -BIG, BIG, -BIG, BIG),                   # nose face
                 box(X_NOSE - 1, bx_ + 1, -hb, hb, CAM_Z - hb, CAM_Z + hb),  # camera pocket
                 cyl([L_["screw_x"], 0, -45], [L_["screw_x"], 0, CAM_Z - hb + 0.5], L_["pilot_r"], 16)]
        q = L_["vtx_pitch"] / 2
        for sy_ in (-1, 1):
            for sz_ in (-1, 1):
                yc, zc = sy_ * q, CAM_Z + sz_ * q
                adds.append(cyl([bx_ - 0.5, yc, zc], [bx_ + L_["boss_l"], yc, zc], L_["boss_r"], 24) ^ OUT)
                subs.append(cyl([bx_ - 5, yc, zc], [bx_ + L_["boss_l"] + 1, yc, zc], L_["pilot_r"], 16))
        # antenna exit: teardrop hole (ridge toward +x = up in print) through the top skin
        ax_, ar_ = L_["ant_x"], L_["ant_r"]
        ring_ = [[ax_ + ar_ * np.cos(t), ar_ * np.sin(t), zz] for t in np.linspace(0, 2 * np.pi, 24, endpoint=False)
                 for zz in (20.0, 50.0)]
        subs.append(hull(ring_ + [[ax_ + 1.414 * ar_, 0.0, zz] for zz in (20.0, 50.0)]))
        cam_end = L_["comp_x0"] - 2.5
    else:
        cam_end = CAM_FACE_X + CAM_DEPTH
        adds.append(OUT ^ box(-BIG, cam_end + 2.5, -BIG, BIG, -BIG, BIG))
        h = CAM_W / 2 + 0.25
        subs += [box(-BIG, X_NOSE, -BIG, BIG, -BIG, BIG),                       # nose face
                 cyl([X_NOSE - 1, 0, CAM_Z], [CAM_FACE_X + 0.5, 0, CAM_Z], LENS_D / 2 + HOLE),
                 box(CAM_FACE_X, cam_end + 3, -h, h, CAM_Z - h, CAM_Z + h),
                 cyl([CAM_FACE_X + CAM_SCREW_DX, -40, CAM_Z],
                     [CAM_FACE_X + CAM_SCREW_DX, 40, CAM_Z], 1.1 + HOLE, 24)]

    # -------------------------------------------------- nose ballast compartment (ABS/ASA)
    if MATERIAL == "abs":
        # sides at y = +-16, 45-deg dam (plane x + z = 57) in front of the battery,
        # open on top (z > -2) -> fill with lead shot + epoxy before gluing C1 to C2
        for sy_ in (1, -1):
            y0_, y1_ = sorted((sy_ * 16.0, sy_ * 17.2))
            cx0_ = cam_end + 2.5 if CAMERA == "lite" else cam_end
            adds.append(prism_xz([(cx0_ - 38, -40), (97, -40), (59, -2), (cx0_, -2)], y0_, y1_) ^ OUT)   # 45-deg front edge
        dam = hull([[57 - zz + dx, yy, zz] for zz in (-40.0, -2.0) for yy in (-17.2, 17.2) for dx in (0.0, 1.7)])
        adds.append(dam ^ OUT)
        comp = (cav(WALL) ^ box(cam_end + 2.5, BIG, -16, 16, -BIG, -2)) - \
            hull([[57 - zz, yy, zz] for zz in (-60.0, 10.0) for yy in (-20, 20)] +
                 [[BIG, yy, zz] for zz in (-60.0, 10.0) for yy in (-20, 20)])
        rep["ballast_cm3"] = comp.volume() / 1e3

    # -------------------------------------------------- battery tray rails
    for yr in BATT_RAIL_Y:
        x0, x1 = BATT_RAIL_X
        zb = -45.0
        H = BATT_FLOOR_Z - zb
        rail = prism_xz([(x0 - H, zb), (x1 + H, zb), (x1, BATT_FLOOR_Z), (x0, BATT_FLOOR_Z)],
                        yr - 1.5, yr + 1.5)
        for xs in STRAP_X:   # velcro strap windows (20 mm strap)
            rail = rail - strap_tunnel(xs, -BIG, BIG)
        adds.append(rail ^ OUT)

    # -------------------------------------------------- avionics decks
    def deck(xr, half_w, ztop, centres, web_t=3.0, lighten=False, fin_end=False):
        """fin_end: the x1 end prints lowest (a deck in C2, which prints nose up)
        and sits inside the part, not on the bed. Its chamfer is flipped so
        the end's bottom edge is lowest, and 45-deg fins every 6.5 mm carry
        that edge (5 mm bridges, which the slicer prints without support)."""
        x0, x1 = xr
        parts = []
        for yr in (-half_w + 4, 0.0, half_w - 4):
            zb = -45.0
            H = ztop - 2.5 - zb
            web = prism_xz([(x0 - H, zb), (x1 + H, zb), (x1, ztop - 2.5), (x0, ztop - 2.5)],
                           yr - web_t / 2, yr + web_t / 2) ^ OUT
            if lighten:
                # diamond holes, points along x (the print-up axis): 45-deg roofs
                zf = max(zs(x, abs(yr), "lower") for x in np.linspace(x0, x1, 9)) + WALL + 2.0
                zt_ = ztop - 2.5 - 2.0
                az = (zt_ - zf) / 2
                if az > 2.0:
                    zc = (zt_ + zf) / 2
                    ax = az + 0.5
                    xc = x0 + ax + 1.0
                    while xc + ax < x1 - 1.0:
                        web = web - prism_xz([(xc - ax, zc), (xc, zc - az), (xc + ax, zc), (xc, zc + az)],
                                             yr - web_t, yr + web_t)
                        xc += 2 * ax + 1.6
            parts.append(web)
        # plate with 45-deg chamfered ends: a square end hangs between the webs
        if fin_end:
            dk = prism_xz([(x0, ztop - 2.5), (x1 + 2.5, ztop - 2.5), (x1, ztop), (x0 - 2.5, ztop)], -half_w, half_w)
            zb = -45.0
            H = ztop - 2.5 - zb
            for yr in np.linspace(-half_w + 0.6, half_w - 0.6, 7):
                parts.append(prism_xz([(x1 - 6.0, zb), (x1 + 2.5 + H, zb), (x1 + 2.5, ztop - 2.5), (x1 - 6.0, ztop - 2.5)],
                                      yr - 0.6, yr + 0.6) ^ OUT)
        else:
            dk = prism_xz([(x0, ztop - 2.5), (x1, ztop - 2.5), (x1 + 2.5, ztop), (x0 - 2.5, ztop)], -half_w, half_w)
        for xc in centres:
            for pitch, r in [(30.5, 1.4), (25.5, 0.9), (20.0, 0.9)]:
                for sx in (-1, 1):
                    for sy_ in (-1, 1):
                        hx, hy = xc + sx * pitch / 2, sy_ * pitch / 2
                        up_ = -1.0 if hx < g.X_CUTS[1] + 28 else 1.0   # C2 prints nose up, C3 tail up
                        dk = dk - hull([[hx + r * np.cos(a), hy + r * np.sin(a), z]
                                        for a in np.linspace(0, 2 * np.pi, 20, endpoint=False)
                                        for z in (ztop - 5, ztop + 1)] +
                                       [[hx + up_ * r * 1.414, hy, z] for z in (ztop - 5, ztop + 1)])   # teardrop
            # wiring hole: a diamond, pointed both ways along x, so it has a 45-deg
            # roof whichever part it lands in (the FC one straddles the C2/C3 joint)
            dk = dk - hull([[xc + 6.0 * np.cos(a), 6.0 * np.sin(a), z] for a in np.linspace(0, 2 * np.pi, 32, endpoint=False)
                            for z in (ztop - 5, ztop + 1)] + [[xc + sx * 6.0 * 1.414, 0, z] for sx in (-1, 1) for z in (ztop - 5, ztop + 1)])
        parts.append(dk ^ OUT)
        return union(parts)

    adds.append(deck(DECK_X, DECK_Y, DECK_Z, [FC_X], web_t=1.2, lighten=True))   # flight controller
    adds.append(deck(VTX_DECK_X, 20.0, VTX_DECK_Z, [VTX_X],      # Walksnail VTX
                     fin_end=VTX_DECK_X[1] < g.X_CUTS[1] + 28 - 5))

    # -------------------------------------------------- spars (sleeve + shear web)
    def spar_line(sy):
        (xa, ya), (xb, yb) = SPAR_A, SPAR_B
        za = 0.5 * (zs(xa, ya, "upper") + zs(xa, ya, "lower"))
        zb_ = 0.5 * (zs(xb, yb, "upper") + zs(xb, yb, "lower"))
        return np.array([xa, sy * ya, za]), np.array([xb, sy * yb, zb_])

    spar_holes = []
    for sy in (1, -1):
        A, B = spar_line(sy)
        d = (B - A) / np.linalg.norm(B - A)
        nrm = np.array([d[1], -d[0], 0.0])
        nrm /= np.linalg.norm(nrm)
        web = hull([A + s * 0.6 * nrm + zz * np.array([0, 0, 1]) for s in (-1, 1) for zz in (-60, 60)]
                   + [B + s * 0.6 * nrm + zz * np.array([0, 0, 1]) for s in (-1, 1) for zz in (-60, 60)])
        adds += [(web - truss_holes(A, B, nrm, SPAR_D / 2 + 1.4, sy)) ^ OUT, cyl(A, B, SPAR_D / 2 + 1.4) ^ OUT]
        spar_holes.append(cyl(A - 0.0 * d, B, SPAR_D / 2 + SPAR_CLR))
    subs += spar_holes

    # -------------------------------------------------- 3 mm rear spars
    def teardrop_cyl(A, B, r, down):
        """cylinder A->B with a 45-deg ridge toward `down` (unit, perp to axis)"""
        return hull([A + r * (np.cos(t) * e1 + np.sin(t) * e2) for e1, e2 in [_frame(B - A)]
                     for t in np.linspace(0, 2 * np.pi, 24, endpoint=False)] +
                    [B + r * (np.cos(t) * e1 + np.sin(t) * e2) for e1, e2 in [_frame(B - A)]
                     for t in np.linspace(0, 2 * np.pi, 24, endpoint=False)] +
                    [A + 1.414 * r * down, B + 1.414 * r * down])

    rear = []
    for sy in (1, -1):
        A, B = rear_spar_line(sy)
        d = (B - A) / np.linalg.norm(B - A)
        nrm = np.array([d[1], -d[0], 0.0]); nrm /= np.linalg.norm(nrm)
        dn = np.array([-1.0, 0, 0]) - np.dot([-1.0, 0, 0], d) * d   # print "down"
        dn /= np.linalg.norm(dn)
        web = hull([P_ + s_ * 0.4 * nrm + zz * np.array([0, 0, 1.0]) for P_ in (A, B)
                    for s_ in (-1, 1) for zz in (-60, 60)])
        r_in = TUBE_D / 2 + TUBE_CLR + HOLE
        adds += [(web - truss_holes(A, B, nrm, r_in + 0.8 + 1.0, sy)) ^ OUT, teardrop_cyl(A, B, r_in + 0.8, dn) ^ OUT]
        subs.append(teardrop_cyl(A - 0 * d, B + 12 * d, r_in, -dn))   # apex up; open at tip
        # the blind inboard end would start in mid-air (C3 prints x-up from its
        # x = 300 face): a tapered foot carries the sleeve down to the bed face
        e1, e2 = _frame(B - A)
        r_s = r_in + 0.8
        xb = g.X_CUTS[1] + 28.0 if PLAN else g.X_CUTS[1]
        if A[0] > xb + 1.0:
            foot = hull([A + r_s * (np.cos(t) * e1 + np.sin(t) * e2) for t in np.linspace(0, 2 * np.pi, 24, endpoint=False)]
                        + [np.array([xb, A[1] + sy_ * 0.6, A[2] + zz]) for sy_ in (-1, 1) for zz in (-r_s, r_s)])
            adds.append(foot ^ OUT)
        rear.append((A.tolist(), B.tolist()))
    rep["rear_spars"] = rear

    # -------------------------------------------------- hatch ledge + magnets
    P = HATCH_P
    ring = P.buffer(1.0, join_style=2).difference(P.buffer(-PRO["LEDGE_W"], join_style=2))
    ztop = 100.0
    adds.append(prism_xy(ring, HATCH_ZCUT, ztop) ^ (I(WALL - 0.15) - I(PRO["LEDGE_D"])))
    def tdrop(mx, my, r, down, z0=-10, z1=80):
        """z-axis cylinder with a 45-deg point toward `down` (+-1 along x): a
        round boss or hole lying across the print direction, printed without
        support. Bosses point down (their underside), holes point up (roof)."""
        pts = [[mx + r * np.cos(a), my + r * np.sin(a), z] for a in np.linspace(0, 2 * np.pi, 32, endpoint=False)
               for z in (z0, z1)]
        pts += [[mx + down * r * 1.75, my, z] for z in (z0, z1)]   # 55-deg flanks
        return hull(pts)
    # frame pieces: C2 prints nose up (down = +x), C3 prints x up (down = -x)
    frame_down = lambda mx: 1.0 if mx < g.X_CUTS[1] + 28 else -1.0
    for (mx, my) in MAGNETS:
        keep = box(-BIG, BIG, BATT_CLEAR_Y, BIG, -BIG, BIG) if my > 0 else box(-BIG, BIG, -BIG, -BATT_CLEAR_Y, -BIG, BIG)
        adds.append((tdrop(mx, my, MAG_D / 2 + 2.0, frame_down(mx)) ^ (I(3.2) - I(6.5))) ^ keep)
    hatch_clear = prism_xy(P, HATCH_ZCUT, ztop) ^ (O - I(1.1))
    mag_sub = []
    for (mx, my) in MAGNETS:
        mag_sub.append(tdrop(mx, my, MAG_D / 2 + 1.5, -frame_down(mx)) ^ (O - I(3.2)))   # hatch boss clearance (a hole in the frame)
        mag_sub.append(tdrop(mx, my, MAG_D / 2 + 0.15 + HOLE, -frame_down(mx)) ^ (O - I(3.2 + MAG_H + 0.1)))
    subs += [hatch_clear] + mag_sub

    # -------------------------------------------------- elevons (hinge geometry)
    def hinge_pts(sy):
        pts = []
        for y in (g.ELEVON_Y0, g.ELEVON_Y1):
            xh = float(g.x_le(y) + (1 - g.ELEVON_CF) * g.chord(y))
            pts.append(np.array([xh, sy * y, zs(xh, y, "upper")]))
        return pts

    elevon_data = []
    for sy in (1, -1):
        H0, H1 = hinge_pts(sy)
        d = (H1 - H0) / np.linalg.norm(H1 - H0)
        a = np.array([sy * d[1], -sy * d[0], 0.0])
        a /= np.linalg.norm(a)
        if a[0] < 0:
            a = -a
        zh = np.array([0, 0, 1.0])
        tilt = np.tan(np.radians(28))

        def region(s0, s1, ya, yb, tilted):
            """aft of the hinge plane (vertical or tilted), between y = ya..yb"""
            pts = []
            for p in (H0 - 80 * d, H1 + 80 * d):
                for zz in (-60.0, 60.0):
                    sh = (-zz * tilt) if tilted else 0.0
                    for s in (s0, s1):
                        pts.append(p + (s + (sh if s == s0 else 0)) * a + zz * zh)
            y0_, y1_ = sorted((sy * ya, sy * yb))
            return hull(pts) ^ box(-BIG, BIG, y0_, y1_, -BIG, BIG)

        Y0, Y1 = g.ELEVON_Y0, g.ELEVON_Y1
        EG = 2.5   # spanwise end gap: a swept hinge moves the elevon ends sideways
        cut = region(-0.6, 300, Y0 - EG, Y1 + EG, False)
        # hinge wall runs 1 mm past each end wall: the hinge is swept, so an end
        # wall's lowest edge (the panels print x-up) would otherwise hang
        panel_walls = (region(-1.6, -0.6, Y0 - EG - 1, Y1 + EG + 1, False) +
                       region(-0.6, 300, Y0 - EG - 1, Y0 - EG, False) +
                       region(-0.6, 300, Y1 + EG, Y1 + EG + 1, False)) ^ OUT
        el_region = region(0.0, 300, Y0, Y1, True)
        el_walls = ((el_region - region(1.0, 300, Y0, Y1, True)) +
                    region(0.0, 300, Y0, Y0 + 1, True) +
                    region(0.0, 300, Y1 - 1, Y1, True)) ^ OUT
        adds.append(panel_walls)
        subs.append(cut)
        elevon_data.append((sy, el_region, el_walls))

    # -------------------------------------------------- servo pockets
    # Parallelogram pocket between the two swept spars. Its front/rear walls run
    # parallel to the spars (42-44 deg to the print axis) -> self-supporting,
    # no bridge, and the pocket can never cut into either spar.
    servo_info = {}
    (sxa, sya), (sxb, syb) = SPAR_A, SPAR_B
    main_x = lambda yy: sxa + (yy - sya) * (sxb - sxa) / (syb - sya)
    rear_x = lambda yy: REAR_TIP_X - REAR_SLOPE * (g.HALF - yy)
    r_main = SPAR_D / 2 + 1.4
    r_rear = (TUBE_D / 2 + TUBE_CLR + HOLE + 0.8) * 1.414 + 0.4
    yc, W = SERVO["y"], SERVO["W"]
    y0, y1 = yc - W / 2, yc + W / 2
    front = lambda yy: main_x(yy) + r_main + 1.2 + SERVO["clear"]
    rear = lambda yy: rear_x(yy) - r_rear - 1.2 - SERVO["clear"]
    poly_r = Polygon([(front(y0), y0), (rear(y0), y0), (rear(y1), y1), (front(y1), y1)])
    corners = [(front(y0), y0), (rear(y0), y0), (rear(y1), y1), (front(y1), y1)]
    zl = max(zs(x, yy, "lower") for x, yy in corners)
    ztop_p = zl + SERVO["depth"]
    for sy in (1, -1):
        poly = poly_r if sy > 0 else Polygon([(x, -yy) for x, yy in poly_r.exterior.coords])
        pocket = prism_xy(poly, -60, ztop_p)
        walls = (prism_xy(poly.buffer(1.2, join_style=2), -60, ztop_p + 1.2) ^ OUT) - pocket
        adds.append(walls)
        subs.append(pocket)
        # servo-lead hole through the inboard wall: a diamond (45-deg roof both ways)
        cx = 0.5 * (front(y0) + rear(y0))
        cz = ztop_p - 4.5
        ya_, yb_ = sorted((sy * (y0 - 3.0), sy * (y0 + 0.5)))
        subs.append(hull([[cx + dx, yy, cz + dz] for yy in (ya_, yb_)
                          for dx, dz in ((3.2, 0), (-3.2, 0), (0, 3.2), (0, -3.2))]))
    body_room = min(rear(y0), rear(y1)) - max(front(y0), front(y1))
    servo_info = dict(y=yc, x_front=(front(y0), front(y1)), x_rear=(rear(y0), rear(y1)),
                      z_top=ztop_p, body_room_x=body_room, width=W,
                      skin_clear=min(zs(x, yy, "upper") for x, yy in corners + [(0.5 * (front(yc) + rear(yc)), yc)])
                      - WALL - ztop_p - 1.2)
    rep["servo"] = servo_info

    # -------------------------------------------------- motor firewall holes
    for sy in (1, -1):
        c = np.array([g.FIREWALL_X, sy * g.MOTOR_Y, NAC_ZC])
        # shaft / circlip: 13 mm deep, so it stops short of the pyramid's apex
        # (a deeper hole cut the apex into four loose tips that needed support)
        subs.append(cyl(c + [-13, 0, 0], c + [1, 0, 0], 5.0))
        adds.append(apex_strut(sy) ^ OUT)
        for k in range(4):
            ang = np.radians(22.5 + 90 * k)
            p = c + [0, MOTOR_PLATE_ATTACH_R * np.cos(ang), MOTOR_PLATE_ATTACH_R * np.sin(ang)]
            subs.append(cyl(p + [-10, 0, 0], p + [1, 0, 0], 0.85, 16))       # M2 self-tap pilots
        # motor-wire exit: radial hole through the nacelle underside
        wc = c + [-9, 0, 0]
        subs.append(hull([[wc[0] + 3.5 * np.cos(a), wc[1] + 3.5 * np.sin(a), wc[2] + dz]
                          for a in np.linspace(0, 2 * np.pi, 24, endpoint=False) for dz in (-30, 0)] +
                         [[wc[0] + 3.5 * 1.414, wc[1], wc[2] + dz] for dz in (-30, 0)]))   # teardrop: 45-deg roof

    # -------------------------------------------------- VTX antenna exit
    ax, ay = ANTENNA_XY
    up_ = 1.0 if ax > g.X_CUTS[1] + 28 else -1.0     # point the teardrop up in print
    subs.append(hull([[ax + 3.3 * np.cos(a), ay + 3.3 * np.sin(a), z] for a in np.linspace(0, 2 * np.pi, 24, endpoint=False)
                      for z in (-5, 60)] + [[ax + up_ * 3.3 * 1.414, ay, z] for z in (-5, 60)]))

    # -------------------------------------------------- sharklet geometry
    SO, SI, tube, split = sharklet_solids()
    for side in (1, -1):
        nub = SO ^ box(-BIG, SAD_X0, -BIG, BIG, -BIG, BIG)       # root LE nose -> R1 / L1
        adds.append(nub if side > 0 else mirror_y(nub))

    # -------------------------------------------------- assemble
    # geodesic skin lattice (excluded under the hatch and inside the nacelles)
    lat = lattice_poly(sbox(-10, -260, 640, 260))
    lat_excl = unary_union([le_strip(), HATCH_P.buffer(1.5, join_style=2)])
    lat_up = lat.difference(lat_excl)        # ribs on the upper skin stop at the hatch
    lat_lo = lat.difference(le_strip())      # the lower skin has no hatch
    skin_lat = union([tapered_ribs(lat_up, lat_excl, PRO["RIB_H"], HATCH_ZCUT, 200),
                      tapered_ribs(lat_lo, le_strip(), PRO["RIB_H"], -80, HATCH_ZCUT)]) - CLOSE
    rep["lattice_cm3"] = skin_lat.volume() / 1e3
    if os.environ.get("SR72_LATTICE", "1") != "0":
        adds.append(skin_lat)
    frame = union([hull_m] + adds)
    frame = frame - union(subs)
    # keep the battery envelope free of internal structure (skin is kept)
    bx0 = BATT_RAIL_X[0] + 1.0
    env = box(bx0, bx0 + BATT_LEN + 2, -BATT_W / 2 - 0.8, BATT_W / 2 + 0.8,
              BATT_FLOOR_Z, BATT_FLOOR_Z + BATT_H + 0.5)
    frame = frame - (env - (OUT - cav(WALL)))
    if PLAN:
        # short pieces leave no 22 mm gap between flanges, so the battery strap
        # runs through a tunnel cut across rails and joint flanges (skin kept)
        for sx in STRAP_X:
            tun = strap_tunnel(sx, -BATT_W / 2 - 4, BATT_W / 2 + 4)
            frame = frame - (tun - (OUT - cav(WALL)))
    rep["battery_envelope_x"] = (bx0, bx0 + BATT_LEN + 2)

    # -------------------------------------------------- elevon parts
    elevons = []
    shell = OUT - cav(WALL)
    for sy, el_region, el_walls in elevon_data:
        e = ((shell ^ el_region) + el_walls)
        # control-horn hardpoint at the servo station: a solid rib from the
        # elevon's inboard end (its bed face) up to 3.5 mm past the horn line,
        # so it never starts in mid-air (no bridge); also stiffens the elevon root
        yh = SERVO["y"]
        xh_ = float(g.x_le(yh) + (1 - g.ELEVON_CF) * g.chord(yh))
        xr = box(xh_ - 2, xh_ + 22, *sorted((sy * (g.ELEVON_Y0 - 1), sy * (yh + 3.5))), -BIG, BIG)
        e = e + (OUT ^ xr ^ el_region)
        elevons.append((sy, e))

    # -------------------------------------------------- sharklets
    H0, H1 = hinge_pts(1)
    xh = lambda y: H0[0] + (y - H0[1]) * (H1[0] - H0[0]) / (H1[1] - H0[1])
    tip_poly = tip_outline()
    OP = I(-WRAP_T)          # outer skin offset outward by WRAP_T
    wrap = (OP - O) ^ box(SAD_X0, BIG, g.HALF - WRAP_W, g.HALF, -BIG, BIG)
    # the collar reaches 3 mm inboard so it overlaps the skin wrap: from
    # HALF - 1.5 the wrap and collar were left 0.7 mm apart once the wing was
    # subtracted, and the wrap printed as two loose 0.6 mm skins
    collar = (prism_xz(list(tip_poly.buffer(WRAP_T).exterior.coords)[:-1], g.HALF - 3.0, g.HALF + 0.6) - O) \
        ^ box(SAD_X0, BIG, -BIG, BIG, -BIG, BIG)
    ya = g.HALF - WRAP_W - 1
    yb = g.ELEVON_Y1 + 3.0
    el_clear = prism_xy(Polygon([(xh(ya) - 1.5, ya), (xh(yb) - 1.5, yb), (800, yb), (800, ya)]), -BIG, BIG)
    A, B = rear_spar_line(1)
    d = (B - A) / np.linalg.norm(B - A)
    tn, off, P0 = split
    tA, tB, tdir = tube
    r_t = TUBE_D / 2 + TUBE_CLR + HOLE
    # --- root + bend part (printed x-up): hollow, solid 1.2 mm cap at the split
    root_o = SO.trim_by_plane(-tn, -off)                       # keep t.p <= off
    root_i = SI.trim_by_plane(-tn, -(off - 1.2)) if SI is not None else None
    root = root_o - root_i if root_i is not None else root_o
    dn_r = np.array([-1.0, 0, 0]) - np.dot([-1.0, 0, 0], tdir) * tdir
    dn_r /= np.linalg.norm(dn_r)
    t_in = 14.0                                                 # tube length inside the root
    sleeve = teardrop_cyl(tA - t_in * tdir - 2 * tdir, tA + 2 * tdir, r_t + 0.8, dn_r) ^ root_o
    # the sleeve's inner end hung in mid-air ~5 mm from the wall: a tapered strut
    # carries on down the tube line into the root skin (59 deg, prints unsupported)
    sA, sB = tA - (t_in + 2) * tdir, tA - 44.0 * tdir
    e1_, e2_ = _frame(tdir)
    rs_ = r_t + 0.8
    strut = hull([sA + rs_ * (np.cos(t) * e1_ + np.sin(t) * e2_) for t in np.linspace(0, 2 * np.pi, 24, endpoint=False)]
                 + [sA + 1.414 * rs_ * dn_r]
                 + [sB + 1.5 * (np.cos(t) * e1_ + np.sin(t) * e2_) for t in np.linspace(0, 2 * np.pi, 16, endpoint=False)]
                 + [sB + 1.414 * 1.5 * dn_r]) ^ root_o
    root = ((root + sleeve + strut) ^ box(SAD_X0, BIG, -BIG, BIG, -BIG, BIG)) + wrap + collar
    if PLAN and PLAN.get("shark"):
        # root split at x = SPLIT_2H["shark"]: flat flange on the upper piece's
        # bed face, 45-deg stepped flange under the lower piece's top face
        xs_ = PLAN["shark"]
        rows_s = sharklet_rows()[0]
        n_ = (rows_s.shape[1] + 1) // 2
        U_ = [n_ - 1 - k for k in range(n_)]
        L_ = [n_ - 1] + [n_ - 1 + k for k in range(1, n_)]

        def s_in(t):
            m = skin.inner_from_rows(rows_s, U_, L_, float(t))
            return m if m is not None else Manifold()
        fl = [(root_o - s_in(FLANGE)) ^ box(xs_, xs_ + PRO["BED_FL"], -BIG, BIG, -BIG, BIG)]
        for k, t in enumerate(np.arange(FLANGE, 1.19, -0.4)):
            fl.append((root_o - s_in(t)) ^ box(xs_ - (k + 1) * 0.4, xs_ - k * 0.4, -BIG, BIG, -BIG, BIG))
        root = root + union(fl)
    root = root - el_clear - teardrop_cyl(tA - t_in * tdir, tA + 3 * tdir, r_t, -dn_r) \
        - cyl(B - 2 * d, B + 10 * d, TUBE_D / 2 + TUBE_CLR + HOLE, 24)
    # --- blade (printed standing on the split face, spine up): solid, thin
    blade = SO.trim_by_plane(tn, off)                          # keep t.p >= off
    dn_b = tn - np.dot(tn, tdir) * tdir                        # print-up, perpendicular to the tube
    dn_b /= np.linalg.norm(dn_b)
    blade = blade - teardrop_cyl(tA - 3 * tdir, tB, r_t, dn_b)  # apex up in the blade's print frame
    root = root - frame                                        # never overlap the wing
    blade = blade - frame
    sharklets = [(1, root, blade), (-1, mirror_y(root), mirror_y(blade))]
    rep["sharklet_root_cm3"] = root.volume() / 1e3
    rep["sharklet_blade_cm3"] = blade.volume() / 1e3
    tS = tA - t_in * tdir
    rep["winglet_tubes"] = [[tS.tolist(), tB.tolist()], [(tS * [1, -1, 1]).tolist(), (tB * [1, -1, 1]).tolist()]]
    rep["winglet_tube_len"] = float(np.linalg.norm(tB - tS))
    rep["split"] = [tn.tolist(), off, P0.tolist()]
    bbx = SO.bounding_box()
    rep["span_with_sharklets"] = float(2 * bbx[4])
    rep["sharklet_top_z"] = float(bbx[5])
    rep["sharklet_tip_x"] = float(bbx[3])

    # -------------------------------------------------- hatch
    Pg = P.buffer(-0.25, join_style=2)
    hatch = prism_xy(Pg, HATCH_ZCUT, ztop) ^ (O - I(WALL))
    rib_excl = unary_union([sbox(HATCH_SPLIT_X - 5, -50, HATCH_SPLIT_X + 5, 50),
                            sbox(g.X_CUTS[0] - 7, -50, g.X_CUTS[0] + 7, 50)] +
                           [Point(mx, my).buffer(6.5) for mx, my in MAGNETS])
    rib_dom = P.buffer(-7.5, join_style=2)
    ribs = lattice_poly(rib_dom).union(sbox(80, -0.6, 400, 0.6).intersection(rib_dom))
    # the outer end of each rib (at the hatch edge) also tapers
    rib_excl = unary_union([rib_excl, sbox(-500, -500, 1000, 500).difference(rib_dom)])
    ribs = ribs.difference(rib_excl)
    hatch = hatch + tapered_ribs(ribs, rib_excl, 4.5 - WALL, HATCH_ZCUT - 10, ztop)
    for (mx, my) in MAGNETS:
        hd = 1.0 if mx < HATCH_SPLIT_X else -1.0      # H1 prints x down, H2 x up
        hatch = hatch + (tdrop(mx, my, MAG_D / 2 + 0.75, hd) ^ (I(WALL - 0.15) - I(3.0)))
        hatch = hatch - (tdrop(mx, my, MAG_D / 2 + 0.15 + HOLE, -hd) ^ (I(0.95) - I(3.2)))
    hatch_f = hatch ^ box(-BIG, HATCH_SPLIT_X, -BIG, BIG, -BIG, BIG)
    hatch_r = hatch ^ box(HATCH_SPLIT_X, BIG, -BIG, BIG, -BIG, BIG)

    return frame, elevons, hatch_f, hatch_r, rep, sharklets


OUTER_CUT_X = 425.0
# extra chordwise cuts so no piece prints longer than ~half the old longest (C3, 14.9 h)
C2_SPLIT_X = 182.0     # C2a (92-182) / C2b (182-272)
C3_SPLITS = (332.0, 392.0)   # C3a (272-332) / C3b (332-392) / C3c (392-452)


# ================================================================== shared helpers
def _frame(v):
    v = np.asarray(v, float); v = v / np.linalg.norm(v)
    a = np.array([0, 0, 1.0]) if abs(v[2]) < 0.9 else np.array([1.0, 0, 0])
    e1 = np.cross(v, a); e1 /= np.linalg.norm(e1)
    return e1, np.cross(v, e1)


LAT_LE_CLEAR = 12.0      # no lattice ribs within this distance (mm) of the leading edge


def le_strip(d=LAT_LE_CLEAR):
    """Planform strip along the leading edge, d mm deep (and at least 6 % of
    the chord). Ribs crossing the rounded nose would cut the curved skin at a
    grazing angle and leave thin, flat, hanging slivers (they need support);
    the nose is the stiffest part of the skin anyway."""
    ys = np.linspace(-g.HALF - 5, g.HALF + 5, 400)
    front = [(float(g.x_le(min(abs(y), g.HALF))) + max(d, 0.06 * float(g.chord(min(abs(y), g.HALF)))), y) for y in ys]
    return Polygon([(-50.0, ys[0])] + front + [(-50.0, ys[-1])])


def lattice_poly(region):
    """Two families of straight ribs at +-LAT_ANG to x, pitch LAT_PITCH."""
    t = PRO["RIB_T"]
    lines = []
    for sgn in (1, -1):
        a = np.radians(sgn * LAT_ANG)
        dvec = np.array([np.cos(a), np.sin(a)])
        nvec = np.array([-dvec[1], dvec[0]])
        for k in range(-40, 41):
            c = np.array([300.0, 0.0]) + k * LAT_PITCH * nvec
            lines.append(LineString([c - 900 * dvec, c + 900 * dvec]).buffer(t / 2, cap_style=2))
    return unary_union(lines).intersection(region)


def truss_holes(A, B, nrm, r_sleeve, sy, wall_gap=2.2, step_min=3.0):
    """Diamond lightening holes in a spar web (plane of the spar axis and z),
    above and below the sleeve. Diamonds are elongated along the spar axis,
    which is the in-plane print-up direction, so their roofs are <= 45 deg."""
    d = (B - A) / np.linalg.norm(B - A)
    L = np.linalg.norm(B - A)
    holes = []
    t = 8.0
    while t < L - 8.0:
        p = A + t * d
        x, y = p[0], abs(p[1])
        zu = zs(x, y, "upper") - WALL - wall_gap
        zl = zs(x, y, "lower") + WALL + wall_gap
        made = 0.0
        for lo, hi in ((p[2] + r_sleeve + wall_gap, zu), (zl, p[2] - r_sleeve - wall_gap)):
            h = (hi - lo) / 2
            if h >= 2.0:
                a = max(h * 1.1, 3.0)
                c = np.array([p[0], p[1], (lo + hi) / 2])
                holes.append(hull([c + a * d + w * nrm for w in (-2, 2)] + [c - a * d + w * nrm for w in (-2, 2)] +
                                  [c + h * np.array([0, 0, 1.0]) + w * nrm for w in (-2, 2)] +
                                  [c - h * np.array([0, 0, 1.0]) + w * nrm for w in (-2, 2)]))
                made = max(made, a)
        t += 2 * max(made, 3.0) + step_min
    return union(holes)


def teardrop_cyl(A, B, r, down):
    """cylinder A->B with a 45-deg ridge toward `down` (unit, perp to axis)"""
    e1, e2 = _frame(B - A)
    ring = [r * (np.cos(t) * e1 + np.sin(t) * e2) for t in np.linspace(0, 2 * np.pi, 24, endpoint=False)]
    return hull([A + v for v in ring] + [B + v for v in ring] + [A + 1.414 * r * down, B + 1.414 * r * down])


def firewall_closure(sy):
    """Solid block closing the blunt pod end; 45-deg faces toward the cavity
    (no bridging when the tail prints x-up). Doubles as the motor firewall.
    Its apex points into the cavity, i.e. down in print: see apex_strut()."""
    X, yc, zc, H = g.FIREWALL_X + 1.0, sy * g.MOTOR_Y, NAC_ZC, 22.0
    y0, y1 = yc - 22.0, yc + 22.0
    pts = [[X, yy, zz] for yy in (y0, y1) for zz in (zc - 21.0, zc + 21.0)]
    pts += [[X - H, yy, zc] for yy in (min(y0, y1) + H, max(y0, y1) - H)]
    return hull(pts)


def apex_strut(sy):
    """A pyramid apex pointing down in print starts as a loose point in
    mid-air inside the closed pod. This 45-deg strut carries it to the pod's
    lower wall, so every layer stands on the one below."""
    ap = np.array([g.FIREWALL_X + 1.0 - 22.0, sy * g.MOTOR_Y, NAC_ZC])
    return cyl(ap + [1.0, 0, 1.0], ap + [-22.0, 0, -22.0], 1.6, 16)


def sharklet_rows(n=90):
    """Lofted sharklet sections (right side). Row 0 is exactly the wing-tip
    station, so the sharklet continues the wing without a step.
    Root + bend: trailing edge straight (prints chordwise without support).
    Blade: trailing edge sweeps back progressively while the leading edge
    curves back into it -> rounded point aft at the tip (A350 sharklet)."""
    tip = g.station_points(g.HALF, n)
    xle0 = tip[:, 0].min()
    c0 = tip[:, 0].max() - xle0
    iu = int(np.argmin(np.abs(tip[:n, 0] - (xle0 + 0.3 * c0))))
    il = n - 1 + int(np.argmin(np.abs(tip[n - 1:, 0] - (xle0 + 0.3 * c0))))
    z0 = 0.5 * (tip[iu, 2] + tip[il, 2])
    a_ = tip[:, 0] - xle0
    b_ = tip[:, 2] - z0
    sgn = np.r_[np.ones(n), -np.ones(n - 1)]
    th = np.radians(SHK_CANT)
    s_b = SHK_R * th
    S = s_b + SHK_L
    s_sp = s_b + SHK_SPLIT
    ss = np.unique(np.r_[np.linspace(0, s_b, 26), s_sp, np.linspace(s_b, S, 40)])
    # leading edge sweep grows along the spine
    lam = np.radians(SHK_SWEEP + (SHK_SWEEP_TIP - SHK_SWEEP) * (ss / S) ** 2)
    xle_s = xle0 + np.r_[0, np.cumsum(0.5 * (np.tan(lam[1:]) + np.tan(lam[:-1])) * np.diff(ss))]
    # trailing edge: straight (very slightly forward) to the split, then sweeps back
    lte = np.where(ss <= s_sp, np.radians(-2.0),
                   np.radians(SHK_TE_TIP) * np.clip((ss - s_sp) / (S - s_sp), 0, 1) ** 1.2)
    xte_s = xle0 + c0 + np.r_[0, np.cumsum(0.5 * (np.tan(lte[1:]) + np.tan(lte[:-1])) * np.diff(ss))]
    t_min = 1.2 / max(1e-6, (b_.max() - b_.min()))         # keep >= 1.2 mm thick
    rows = []
    for j_, s_ in enumerate(ss):
        if s_ <= s_b:
            ang = s_ / SHK_R
            yy, zz = SHK_R * np.sin(ang), SHK_R * (1 - np.cos(ang))
        else:
            ang = th
            yy = SHK_R * np.sin(th) + (s_ - s_b) * np.cos(th)
            zz = SHK_R * (1 - np.cos(th)) + (s_ - s_b) * np.sin(th)
        ny, nz = -np.sin(ang), np.cos(ang)
        f = s_ / S
        c_lin = xte_s[j_] - xle_s[j_]
        rnd = 1.0 if f <= SHK_ROUND else np.sqrt(max(0.0, 1 - ((f - SHK_ROUND) / (1 - SHK_ROUND)) ** 2))
        c = max(c_lin * rnd, 3.0)                    # LE swings back into a rounded point
        k = max((c / c0) * (1 + (SHK_TCR - 1) * f), t_min)
        X = (xte_s[j_] - c) + a_ * c / c0
        Bn = b_ * k + sgn * 0.5 * g.TE_THICK * (1 - k) * (a_ / c0) ** 2    # keep a printable TE
        rows.append(np.c_[X, g.HALF + yy + Bn * ny, z0 + zz + Bn * nz])
    spine_sp = np.array([0.0, g.HALF + SHK_R * np.sin(th) + SHK_SPLIT * np.cos(th),
                         z0 + SHK_R * (1 - np.cos(th)) + SHK_SPLIT * np.sin(th)])
    tdir = np.array([0.0, np.cos(th), np.sin(th)])
    return np.array(rows), ss, s_b, S, spine_sp, tdir


def sharklet_solids():
    """Returns root outer/inner, blade (solid), tube line and split plane."""
    rows, ss, s_b, S, P0, tn = sharklet_rows()
    n = (rows.shape[1] + 1) // 2
    U = [n - 1 - k for k in range(n)]
    L = [n - 1] + [n - 1 + k for k in range(1, n)]
    SO = skin.to_manifold(*skin.loft(rows, U, L))
    SI = skin.inner_from_rows(rows, U, L, WALL)
    off = float(np.dot(tn, P0))

    def mid(j):
        r = rows[j]
        xs_u = r[U][:, 0]
        uu = (xs_u - xs_u.min()) / (xs_u.max() - xs_u.min())
        k = int(np.argmin(np.abs(uu - SHK_TUBE_U)))
        return 0.5 * (r[U[k]] + r[L[k]]), np.linalg.norm(r[U[k]] - r[L[k]])
    j0 = int(np.searchsorted(ss, s_b + SHK_SPLIT))
    js = [j for j in range(j0, len(ss)) if mid(j)[1] >= TUBE_D + 2 * (TUBE_CLR + 0.6) + 0.4]
    tA, tB = mid(js[0])[0], mid(js[-1])[0]
    tdir = (tB - tA) / np.linalg.norm(tB - tA)
    return SO, SI, (tA, tB, tdir), (tn, off, P0)


def blade_to_print(m, tn, P0):
    """Blade prints standing on its split face, growing along the spine."""
    e1 = np.array([1.0, 0, 0])
    e3 = tn / np.linalg.norm(tn)
    e2 = np.cross(e3, e1)
    Rm = np.vstack([e1, e2, e3])
    M = np.c_[Rm, -Rm @ P0]
    m = m.transform(M)
    bb = m.bounding_box()
    return m.translate([-(bb[0] + bb[3]) / 2, -(bb[1] + bb[4]) / 2, -bb[2]])


def rear_spar_line(sy):
    """3 mm rear spar: straight line at mid-thickness, inboard end y=REAR_Y0,
    exits the tip face at x=REAR_TIP_X."""
    pts = []
    for y in (REAR_Y0, g.HALF - 1.0):
        x = REAR_TIP_X - REAR_SLOPE * (g.HALF - y)
        pts.append(np.array([x, sy * y, 0.5 * (zs(x, y, "upper") + zs(x, y, "lower"))]))
    A, B = pts
    d = (B - A) / np.linalg.norm(B - A)
    return A, B + d * (1.0 / abs(d[1]))       # extend exactly to the tip face


def tip_outline():
    tip = g.station_points(g.HALF, 90)
    return Polygon(tip[:, [0, 2]]).buffer(0)


def fin_outline():
    xte = float(g.x_te(g.HALF))
    fin_q = Polygon([(xte - 150, -2), (xte, -2), (xte + 18, 62), (xte - 60, 62)])
    return unary_union([tip_outline(), fin_q]).buffer(0.01).buffer(-0.01)


def fin_tube_line():
    """3 mm fin spar (x, z): parallel to the fin LE at ~38 % chord, open at the
    fin's bottom edge, blind 6 mm below the top."""
    xte = float(g.x_te(g.HALF))
    le0, le1 = np.array([xte - 150, -2.0]), np.array([xte - 60, 62.0])
    dv = (le1 - le0) / np.linalg.norm(le1 - le0)
    top = np.array([xte - 60 + 0.38 * 78 - 6 * dv[0] / dv[1], 56.0])
    outline = fin_outline()
    seg = LineString([top, top - 250 * dv]).intersection(outline)
    pts = np.array(seg.coords if seg.geom_type == "LineString" else
                   [c for gg in seg.geoms for c in gg.coords])
    bot = pts[np.argmax(np.linalg.norm(pts - top, axis=1))]
    return bot, top, dv


# ================================================================== fins
def fin(sy):
    """End-plate fin, flat inner face (glued to the wing-tip face), domed
    outer face -> prints flat-face-down with no support."""
    outline = fin_outline()
    base = g.HALF + SAD_T        # fin glues onto the outer face of the saddle
    zmin, zmax = outline.bounds[1] + 0.3, outline.bounds[3] - 0.3
    zr = np.linspace(zmin, zmax, 90)
    n = 50
    s = g.cos_space(n)
    thk = np.full(n, PRO["FIN_PLATE"])        # thin membrane; veins carry the load
    rows = []
    for z in zr:
        seg = outline.intersection(LineString([(-BIG, z), (BIG, z)]))
        xs_ = np.array(seg.bounds)[[0, 2]]
        x = xs_[0] + s * (xs_[1] - xs_[0])
        top = np.c_[x, base + thk, np.full(n, z)]
        bot = np.c_[x, np.full(n, base), np.full(n, z)]
        rows.append(np.vstack([top[::-1], bot]))
    rows = np.array(rows)
    U = [n - 1 - k for k in range(n)]
    L = [n + k for k in range(n)]
    m = skin.to_manifold(*skin.loft(rows, U, L))
    # 3 mm carbon fin spar in a streamlined bead on the outer face
    bot, top, dv = fin_tube_line()
    D = np.array([dv[0], 0.0, dv[1]])
    P3 = lambda p, yy: np.array([p[0], yy, p[1]])
    e2 = np.cross(D, [0, 1.0, 0])
    yc = base + 2.3
    ends = (P3(bot, yc) - 4 * D, P3(top, yc) + 3 * D)
    bead_pts = []
    for c in ends:
        bead_pts += [c + 2.9 * (np.cos(t) * np.array([0, 1.0, 0]) + np.sin(t) * e2)
                     for t in np.linspace(0, 2 * np.pi, 24, endpoint=False)]
        bead_pts += [c + np.array([0, base - yc, 0]) + w * e2 for w in (-6.5, 6.5)]
    bead = hull(bead_pts) ^ prism_xz(list(outline.exterior.coords)[:-1], base, base + 10)
    r = TUBE_D / 2 + TUBE_CLR + HOLE
    ch_pts = []
    for c in (P3(bot, yc) - 8 * D, P3(top, yc)):
        ch_pts += [c + r * (np.cos(t) * np.array([0, 1.0, 0]) + np.sin(t) * e2)
                   for t in np.linspace(0, 2 * np.pi, 24, endpoint=False)]
        ch_pts.append(c + np.array([0, 1.414 * r, 0]))       # teardrop apex up
    # veins: rim + branches leaving the midrib at 40 deg toward LE and TE
    bot2, top2, dv2 = fin_tube_line()
    nv2 = np.array([-dv2[1], dv2[0]])
    veins = [outline.difference(outline.buffer(-1.6))]
    L2 = np.linalg.norm(top2 - bot2)
    for k in np.arange(10.0, L2, 16.0):
        p0 = bot2 + k * dv2
        for side in (1, -1):
            dirv = np.cos(np.radians(40)) * dv2 + side * np.sin(np.radians(40)) * nv2
            veins.append(LineString([p0, p0 + 150 * dirv]).buffer(0.45, cap_style=2))
    vein_poly = unary_union(veins).intersection(outline)
    vh = PRO["FIN_PLATE"] + 1.2
    vein_m = union([prism_xz(p, base, base + vh)
                    for p in getattr(vein_poly, "geoms", [vein_poly]) if p.area > 1.0])
    m = (m + bead + vein_m) - hull(ch_pts)
    return m if sy > 0 else mirror_y(m)


# ================================================================== motor plate
def motor_plate(kind):
    R = g.NACELLE_R
    cs = CrossSection.circle(R, 96)
    holes = [CrossSection.circle(5.0, 48)]          # shaft / circlip clearance
    cbore = []
    if kind == "M3_16x16_16x19":
        pats = [(11.314, a, 1.65 + HOLE) for a in (45, 135, 225, 315)] + \
               [(8.0, a, 1.65 + HOLE) for a in (0, 180)] + [(9.5, a, 1.65 + HOLE) for a in (90, 270)]
        cb_r = 2.9
    else:  # M2 12x12 + 16x16 (1306 - 1507 class motors)
        pats = [(8.485, a, 1.1) for a in (45, 135, 225, 315)] + \
               [(11.314, a, 1.1) for a in (0, 90, 180, 270)]
        cb_r = 2.1
    for r, a, hr in pats:
        c = (r * np.cos(np.radians(a)), r * np.sin(np.radians(a)))
        holes.append(CrossSection.circle(hr, 24).translate(c))
        cbore.append(CrossSection.circle(cb_r, 32).translate(c))
    for k in range(4):
        a = np.radians(22.5 + 90 * k)
        holes.append(CrossSection.circle(1.15, 24).translate(
            (MOTOR_PLATE_ATTACH_R * np.cos(a), MOTOR_PLATE_ATTACH_R * np.sin(a))))
    plate = Manifold.extrude(cs - CrossSection.batch_boolean(holes, __import__("manifold3d").OpType.Add),
                             MOTOR_PLATE_T)
    # screw heads recessed 2 mm on the firewall side (z = 0 face = bed face)
    plate = plate - Manifold.extrude(CrossSection.batch_boolean(cbore, __import__("manifold3d").OpType.Add), 2.0)
    # print orientation: motor face on the bed, counterbores (firewall side) up
    return plate.mirror([0, 0, 1]).translate([0, 0, MOTOR_PLATE_T])


# ================================================================== modules
def module_defs():
    if PLAN:
        Y = g.Y_JOINT
        d = {}
        cn, on = PLAN.get("centre_names"), PLAN.get("outer_names")
        for i, (a, b_, bed, up) in enumerate(split_segments(PLAN["centre"], centre_rule), 1):
            lo, hi = max(a, 0.0), min(b_, 600.0)
            nm = cn[i - 1] if cn else f"C{i:02d}_x{lo:03.0f}-{hi:03.0f}"
            d[nm] = (a, b_, -Y, Y, "x", bed, up)
        for i, (a, b_, bed, up) in enumerate(split_segments(PLAN["outer"], outer_rule), 1):
            lo, hi = max(a, 0.0), min(b_, 620.0)
            if on:
                d[f"R{i}_{on[i-1]}_R"] = (a, b_, Y, BIG, "x", bed, up)
                d[f"L{i}_{on[i-1]}_L"] = (a, b_, -BIG, -Y, "x", bed, up)
            else:
                d[f"R{i:02d}_x{lo:03.0f}-{hi:03.0f}"] = (a, b_, Y, BIG, "x", bed, up)
                d[f"L{i:02d}_x{lo:03.0f}-{hi:03.0f}"] = (a, b_, -BIG, -Y, "x", bed, up)
        return d
    X1, X2, X3 = g.X_CUTS
    XO = OUTER_CUT_X
    Y = g.Y_JOINT
    # name: (x0, x1, y0, y1, bed_axis, bed_value, up_sign)
    return {
        "C1_nose_camera":   (-BIG, X1, -Y, Y, "x", X_NOSE, +1),
        "C2a_battery_bay_front":  (X1, C2_SPLIT_X, -Y, Y, "x", C2_SPLIT_X, -1),
        "C2b_battery_bay_rear":   (C2_SPLIT_X, X2, -Y, Y, "x", X2, -1),
        "C3a_avionics_bay_front": (X2, C3_SPLITS[0], -Y, Y, "x", X2, +1),
        "C3b_avionics_bay_mid":   (C3_SPLITS[0], C3_SPLITS[1], -Y, Y, "x", C3_SPLITS[0], +1),
        "C3c_avionics_bay_rear":  (C3_SPLITS[1], X3, -Y, Y, "x", C3_SPLITS[1], +1),
        "C4_tail_nacelles": (X3, BIG, -Y, Y, "x", X3, +1),
        "R1_outer_front_R": (-BIG, XO, Y, BIG, "x", XO, -1),
        "R2_outer_rear_R":  (XO, BIG, Y, BIG, "x", XO, +1),
        "L1_outer_front_L": (-BIG, XO, -BIG, -Y, "x", XO, -1),
        "L2_outer_rear_L":  (XO, BIG, -BIG, -Y, "x", XO, +1),
    }


def to_print(m, axis, val, up):
    """Rotate so the bed face sits on z = 0 and the part grows upward."""
    if axis == "x":
        if up > 0:        # +x becomes +z
            m = m.translate([-val, 0, 0]).rotate([0, -90, 0])
        else:             # -x becomes +z
            m = m.translate([-val, 0, 0]).rotate([0, 90, 0])
    elif axis == "y":
        if up > 0:
            m = m.translate([0, -val, 0]).rotate([90, 0, 0])
        else:
            m = m.translate([0, -val, 0]).rotate([-90, 0, 0])
    bb = m.bounding_box()
    m = m.translate([-(bb[0] + bb[3]) / 2, -(bb[1] + bb[4]) / 2, -bb[2]])
    return m


def fit_on_bed(m, bed=BED[0], height=BED[1]):
    """Rotate about z for the smallest footprint, check against the printer bed."""
    tm = to_trimesh(m)
    best = None
    for a in np.arange(0, 180, 1.0):
        R = trimesh.transformations.rotation_matrix(np.radians(a), [0, 0, 1])
        v = trimesh.transform_points(tm.vertices, R)
        ex = v.max(0) - v.min(0)
        for w, d in ((ex[0], ex[1]),):
            ok = (w <= bed[0] and d <= bed[1])
            score = (not ok, max(w / bed[0], d / bed[1]))
            if best is None or score < best[0]:
                best = (score, a, ex)
    (_, _), a, ex = best
    m = m.rotate([0, 0, float(a)])
    bb = m.bounding_box()
    m = m.translate([-(bb[0] + bb[3]) / 2, -(bb[1] + bb[4]) / 2, -bb[2]])
    bb = m.bounding_box()
    size = (bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2])
    fits = size[0] <= bed[0] + 1e-6 and size[1] <= bed[1] + 1e-6 and size[2] <= height + 1e-6
    return m, size, fits


def to_trimesh(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts), process=False)


def overhang_report(m):
    """Area of down-facing surfaces steeper than 45 deg from vertical,
    excluding the bed contact layer. Small values = bridges over holes."""
    tm = to_trimesh(m)
    nz = tm.face_normals[:, 2]
    zc = tm.triangles_center[:, 2]
    bad = (nz < -np.sin(np.radians(45 + 2))) & (zc > 0.3)
    area = tm.area_faces[bad].sum()
    return float(area)


DROPPED = {}


def one_piece(m, name=None):
    """Keep the main solid and its internal cavities; drop loose crumbs and
    zero-volume scraps left by the booleans (they would start in mid-air)."""
    comps = m.decompose()
    if len(comps) <= 1:
        return m
    comps.sort(key=lambda c: -c.volume())
    # negative-volume components are the main solid's internal cavities: keep
    lost = [c for c in comps[1:] if c.volume() > 0.0]
    if not lost:
        return m
    if name and sum(c.volume() for c in lost) > 0.01:
        DROPPED[name] = round(sum(c.volume() for c in lost), 1)
    rest = lost[0]
    for c in lost[1:]:
        rest = rest + c
    return m - rest


def export(m, path):
    tm = to_trimesh(m)
    tm.export(path)


if __name__ == "__main__":
    import time
    t0 = time.time()
    os.makedirs(os.path.join(OUT_DIR, "stl"), exist_ok=True)
    os.makedirs(os.path.join(OUT_DIR, "assembly"), exist_ok=True)
    frame, elevons, hatch_f, hatch_r, rep, sharklets = build()
    print(f"airframe built {time.time()-t0:.1f}s  vol {frame.volume()/1e3:.1f} cm3")

    parts_ac = {}     # aircraft-frame parts (for preview/mass)
    parts_pr = {}     # print-frame parts
    info = {}
    for name, (x0, x1, y0, y1, ax, val, up) in module_defs().items():
        side_ = "front" if abs(val - x0) < 1e-6 or (x0 < -100 and up > 0) else "rear"
        info[name] = dict(label=name.replace("_", " "), stands=(
            "lens face (nose down)" if x0 < -100 and up > 0 else f"{side_} face x{val:.0f}"))
        mm = frame ^ box(x0, x1, y0, y1, -BIG, BIG)
        parts_ac[name] = mm
        parts_pr[name] = to_print(mm, ax, val, up)
    for sy, e in elevons:
        nm = "E_elevon_" + ("R" if sy > 0 else "L")
        parts_ac[nm] = e
        y0 = g.ELEVON_Y0
        parts_pr[nm] = to_print(e, "y", sy * y0, sy)
    parts_ac["H1_hatch_front"] = hatch_f
    parts_ac["H2_hatch_rear"] = hatch_r
    parts_pr["H1_hatch_front"] = to_print(hatch_f, "x", HATCH_SPLIT_X, -1)
    parts_pr["H2_hatch_rear"] = to_print(hatch_r, "x", HATCH_SPLIT_X, +1)
    tn_, off_, P0_ = rep["split"]
    tn_, P0_ = np.array(tn_), np.array(P0_)
    for sy, rt, bl in sharklets:
        side = "R" if sy > 0 else "L"
        if PLAN and PLAN.get("shark"):
            xs_ = PLAN["shark"]
            lo_ = rt ^ box(-BIG, xs_, -BIG, BIG, -BIG, BIG)
            hi_ = rt ^ box(xs_, BIG, -BIG, BIG, -BIG, BIG)
            parts_ac["S1_sharklet_root_lower_" + side] = lo_
            parts_pr["S1_sharklet_root_lower_" + side] = to_print(lo_, "x", SAD_X0, +1)
            parts_ac["S2_sharklet_root_upper_" + side] = hi_
            parts_pr["S2_sharklet_root_upper_" + side] = to_print(hi_, "x", xs_, +1)
        else:
            parts_ac["S_sharklet_root_" + side] = rt
            parts_pr["S_sharklet_root_" + side] = to_print(rt, "x", SAD_X0, +1)
        parts_ac["T_sharklet_blade_" + side] = bl
        mt = np.array([1, sy, 1.0])
        parts_pr["T_sharklet_blade_" + side] = blade_to_print(bl, tn_ * mt, P0_ * mt)
    if PLAN:
        for side in ("R", "L") if PLAN.get("shark") else ():
            info["S1_sharklet_root_lower_" + side] = dict(label=f"Sharklet root lower {side}", stands="front face x425")
            info["S2_sharklet_root_upper_" + side] = dict(label=f"Sharklet root upper {side}",
                                                          stands=f"front face x{PLAN['shark']:.0f}")
        with open(os.path.join(OUT_DIR, "parts_info.json"), "w") as fh:
            json.dump(info, fh, indent=1)
    with open(os.path.join(OUT_DIR, "tubes.json"), "w") as fh:
        json.dump(rep, fh, default=float)
    for kind in ("M3_16x16_16x19", "M2_12x12_16x16"):
        p = motor_plate(kind)
        nm = "M_motor_plate_" + kind
        parts_pr[nm] = p
        for sy in (1, -1):   # aircraft placement (preview / mass) for the M3 version
            if kind.startswith("M3"):
                pa = p.mirror([0, 0, 1]).translate([0, 0, MOTOR_PLATE_T]).rotate([0, 90, 0]).translate([g.FIREWALL_X, sy * g.MOTOR_Y, NAC_ZC])
                parts_ac[f"M_motor_plate_{'R' if sy > 0 else 'L'}"] = pa

    lines = []
    summary = {}
    parts_pr = {k: one_piece(v, k) for k, v in parts_pr.items()}
    parts_ac = {k: one_piece(v) for k, v in parts_ac.items()}
    for nm, m in parts_pr.items():
        m2, size, fits = fit_on_bed(m)
        status = m2.status().name
        oh = overhang_report(m2)
        vol = m2.volume() / 1e3
        lines.append(f"{nm:28s} {size[0]:6.1f} x {size[1]:6.1f} x {size[2]:6.1f} mm  "
                     f"fits {BED_NAME}: {'YES' if fits else 'NO '}  vol {vol:6.1f} cm3  "
                     f"PLA {vol*1.24:6.1f} g  overhang>45deg {oh:7.1f} mm2  {status}")
        export(m2, os.path.join(OUT_DIR, "stl", nm + ".stl"))
        summary[nm] = dict(size=size, fits=fits, vol=vol, overhang=oh)
    for nm, m in parts_ac.items():
        export(m, os.path.join(OUT_DIR, "assembly", nm + ".stl"))
    with open(os.path.join(OUT_DIR, "build_report.txt"), "w") as f:
        f.write("\n".join(lines) + "\n\nloose bits removed (mm3): " + json.dumps(DROPPED) + "\n\n"
                + json.dumps(rep, indent=1, default=float) + "\n")
    print("\n".join(lines))
    print(json.dumps(rep, indent=1, default=float))
    print(f"done {time.time()-t0:.1f}s")

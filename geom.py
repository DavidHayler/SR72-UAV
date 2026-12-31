"""
Shared parametric definition of the SR-72-inspired lifting-body FPV UAV.

Coordinate system (mm):  x = aft (nose at x=0), y = right wing, z = up.
Everything else (CAD build, aero analysis) imports from here, so changing a
number here regenerates a consistent aircraft.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator
import aerosandbox as asb

# ---------------------------------------------------------------- overall
LENGTH = 600.0          # nose to tail tip
SPAN = 450.0            # tip to tip (wing skin, excludes fins)
HALF = SPAN / 2

# ---------------------------------------------------------------- planform
# Leading edge: blended chine/ogive nose -> 52 deg swept outer wing.
_LE_Y = [0, 12, 25, 40, 60, 85, 110, 140, 170, 200, 225]
_LE_X = [0, 16, 42, 78, 130, 190, 245, 292, 334, 374, 408]
# Trailing edge: pointed tail spike between the props, straight TE ahead of
# the prop discs, then swept-back tips (like the reference image).
# straight centre trailing edge (no tail spike), swept-back tips
_TE_Y = [0, 70, 140, 165, 195, 225]
_TE_X = [548, 548, 548, 556, 572, 590]
_le = PchipInterpolator(_LE_Y, _LE_X)
_te = PchipInterpolator(_TE_Y, _TE_X)


def x_le(y):
    return _le(np.abs(y))


def x_te(y):
    return _te(np.abs(y))


def chord(y):
    return x_te(y) - x_le(y)


# ------------------------------------------------------- section properties
T_ROOT = 0.115           # t/c at centreline (lifting body)
T_OUT = 0.098            # t/c of outer wing (S5010 native)
Y_BLEND = 120.0          # spanwise station where native S5010 is reached
WASHOUT_DEG = 3.0        # geometric washout at tip (set from VLM trim study)
Y_TWIST0 = 110.0         # twist starts at the centre/outer joint
TE_THICK = 0.8           # mm, printable trailing edge (2 perimeters)


def tc(y):
    s = np.clip(np.abs(y) / Y_BLEND, 0, 1)
    s = 3 * s**2 - 2 * s**3
    return T_ROOT + (T_OUT - T_ROOT) * s


def twist(y):
    """Incidence in degrees (negative = nose down). Linear washout outboard."""
    s = np.clip((np.abs(y) - Y_TWIST0) / (HALF - Y_TWIST0), 0, 1)
    return -WASHOUT_DEG * s


# ---------------------------------------------------------------- airfoil
# Centre body: MH78 (Hepperle reflexed flying-wing root section, Cm0 > 0)
# Outer wing : S5010 (Selig flying-wing section, best L/D in NeuralFoil study)
# The shapes are normalised to unit thickness and blended spanwise between
# Y_AF0 and Y_AF1, then scaled to the local t/c from tc(y).
Y_AF0, Y_AF1 = 60.0, 120.0


def _shape(name):
    af = asb.Airfoil(name).repanel(n_points_per_side=200)
    up = af.upper_coordinates()[::-1]
    lo = af.lower_coordinates()
    t = af.max_thickness()
    fu = PchipInterpolator(up[:, 0], up[:, 1] / t, extrapolate=False)
    fl = PchipInterpolator(lo[:, 0], lo[:, 1] / t, extrapolate=False)
    x0 = max(up[0, 0], lo[0, 0])
    zle = 0.5 * (fu(x0) + fl(x0))
    # u is clamped into the table range; the true LE point (u=0) is the mean
    return (lambda u: np.where(np.asarray(u) <= 0, zle, fu(np.clip(u, x0, 1.0))),
            lambda u: np.where(np.asarray(u) <= 0, zle, fl(np.clip(u, x0, 1.0))))


_ROOT = _shape("mh78")
_TIP = _shape("s5010")


def af_blend(y):
    s = np.clip((np.abs(y) - Y_AF0) / (Y_AF1 - Y_AF0), 0, 1)
    return 3 * s**2 - 2 * s**3


def section_unit(u, t_c, chord_mm, y=0.0):
    """Upper/lower z (mm, before twist) at chord fractions u.
    Adds a linear TE thickening so the printed TE is >= TE_THICK."""
    b = af_blend(y)
    zu = ((1 - b) * _ROOT[0](u) + b * _TIP[0](u)) * t_c * chord_mm
    zl = ((1 - b) * _ROOT[1](u) + b * _TIP[1](u)) * t_c * chord_mm
    add = 0.5 * TE_THICK * u**2
    return zu + add, zl - add


def cos_space(n):
    b = np.linspace(0, np.pi, n)
    return 0.5 * (1 - np.cos(b))


def skin_u():
    """Chordwise sample fractions of the skin: cosine spacing for the nose,
    plus dense even spacing over the rear 45 % so the blended motor pods
    are smooth (no faceting on the fillet)."""
    return np.unique(np.round(np.r_[cos_space(90), np.arange(0.55, 1.0, 0.004), 1.0], 6))


def station_points(y, n=90, u=None):
    """Closed section loop at span station y (TE upper -> LE -> TE lower).
    Returns (2n-1, 3) array in aircraft coordinates. Pass u (chord
    fractions, 0..1) to override the default cosine spacing of n points."""
    u = cos_space(n) if u is None else np.asarray(u, float)
    n = len(u)
    c = chord(y)
    zu, zl = section_unit(u, tc(y), c, y)
    xu = x_le(y) + u * c
    th = np.radians(twist(y))
    xte = x_te(y)

    def rot(x, z):  # rotate about the TE point (keeps TE line flat)
        dx = x - xte
        return xte + dx * np.cos(th) + z * np.sin(th), -dx * np.sin(th) + z * np.cos(th)

    Xu, Zu = rot(xu, zu)
    Xl, Zl = rot(xu, zl)
    Zu = _smax(Zu, pod_top(Xu, y), pod_k(y))       # blended motor pods
    Zl = _smin(Zl, pod_bot(Xl, y), POD_K_LO)
    upper = np.c_[Xu[::-1], np.full(n, y), Zu[::-1]]
    lower = np.c_[Xl[1:], np.full(n - 1, y), Zl[1:]]
    return np.vstack([upper, lower])


# ------------------------------------------------- blended motor pods
# The pods are part of the skin surface: each is a smooth bump on the upper
# (and lower) surface that rises out of the wing, with a wide inboard fillet
# ramp running down into the centre body. Blended with a smooth max/min so
# there are no creases. The pod's blunt rear end is the firewall at x = 548.
POD_ZC = 14.0            # thrust-line height
POD_X0 = 400.0           # pod starts to rise here
POD_A_OUT = 19.5         # outboard half-width of the pod
POD_A_IN = 38.0          # inboard fillet ramp half-width (reaches the body)
POD_A_BOT = 22.0         # half-width of the lower bulge
POD_K_UP, POD_K_LO = 6.0, 3.5
POD_K_IN = 14.0         # wider blend radius on the inboard flank (smooth fairing)


def pod_k(y):
    """Blend radius of the upper pod/skin smooth-max: wide on the inboard
    flank, easing to POD_K_UP over the pod crest."""
    dy = abs(y) - MOTOR_Y
    if dy >= 0:
        return POD_K_UP
    s_ = min(1.0, -dy / 12.0)
    return POD_K_UP + (POD_K_IN - POD_K_UP) * (3 * s_ ** 2 - 2 * s_ ** 3)


def _pod_r(x):
    L1 = 0.8 * (FIREWALL_X - POD_X0)
    s_ = np.clip((np.asarray(x, float) - POD_X0) / L1, 0, 1)
    return NACELLE_R * (2 * s_ - s_ ** 2)


def _smax(a, b, k):
    h = np.clip(k - np.abs(a - b), 0, None)
    return np.maximum(a, b) + h * h / (4 * k)


def _smin(a, b, k):
    return -_smax(-a, -b, k)


def pod_top(x, y):
    """Upper-surface shape of the pods (very negative where absent)."""
    x = np.asarray(x, float)
    dy = np.abs(y) - MOTOR_Y
    if dy > 0:
        a = np.full_like(x, POD_A_OUT)
    else:   # inboard ramp narrows toward the firewall: no blunt base beside the motor
        t_ = np.clip((FIREWALL_X - x) / 65.0, 0, 1)
        a = POD_A_OUT + (POD_A_IN - POD_A_OUT) * (3 * t_ ** 2 - 2 * t_ ** 3)
    q = np.clip(1 - (dy / a) ** 2, 0, None)
    rr = _pod_r(x) / NACELLE_R
    base = POD_ZC - NACELLE_R
    if dy > 0:
        p = np.sqrt(q)
    else:   # inboard ramp: flatter flank (round q^0.5 at the firewall, which the motor bolts need, to q^1.4) so it fairs smoothly into the body
        p = q ** (0.5 + 0.9 * (3 * t_ ** 2 - 2 * t_ ** 3))
    z = base + 2 * NACELLE_R * rr * p
    # beyond the pod's edge keep falling steeply (continuous, no cut-off), so
    # the smooth max fairs it into the skin without a step
    z = np.where(q > 0, z, base - 4.0 * (np.abs(dy) - a))
    z = z - 4.0 * np.clip(POD_X0 - x, 0, None)
    return np.where(x <= FIREWALL_X + 0.01, z, -1e3)


def pod_bot(x, y):
    x = np.asarray(x, float)
    dy = np.abs(y) - MOTOR_Y
    q = 1 - (dy / POD_A_BOT) ** 2
    if q <= 0:
        return np.full_like(x, 1e3)
    rr = _pod_r(x) / NACELLE_R
    top = POD_ZC + NACELLE_R
    z = top - 2 * NACELLE_R * rr * np.sqrt(q)
    return np.where((x >= POD_X0) & (x <= FIREWALL_X + 0.01), z, 1e3)


def surf_z(x, y, which="upper"):
    """Height of upper/lower skin at (x, y) (ignores twist x-shift: tiny)."""
    c = chord(y)
    u = np.clip((x - x_le(y)) / c, 0, 1)
    zu, zl = section_unit(u, tc(y), c, y)
    th = np.radians(twist(y))
    z = zu if which == "upper" else zl
    z = -(x - x_te(y)) * np.sin(th) + z * np.cos(th)
    if which == "upper":
        return _smax(z, pod_top(x, y), pod_k(y))
    return _smin(z, pod_bot(x, y), POD_K_LO)


def span_stations():
    # dense (0.4 mm) stations across the pod flanks so the fairing is smooth
    ys = np.unique(np.round(np.r_[np.linspace(0, 12, 7), np.arange(12, 34, 1.5),
                                   np.arange(34, 104, 0.4), np.arange(104, 112, 1.0),
                                   np.linspace(112, HALF, 50)], 3))
    return np.r_[-ys[::-1], ys[1:]]


# ---------------------------------------------------------------- layout
Y_JOINT = 110.0          # centre-body / outer-wing joint
X_CUTS = [92.0, 272.0, 452.0]     # chordwise cuts of the centre body
Y_OUTER_CUT = 170.0      # outer wing split into 2 panels (bed size)

# Motors / nacelles
MOTOR_Y = 80.0
FIREWALL_X = 548.0       # rear face of nacelle = motor mounting face
NACELLE_R = 17.5        # pod radius at the firewall (2207 bell ~28 mm + plate screws)
NACELLE_LEN = 125.0
PROP_D = 5.1 * 25.4

# Elevons
ELEVON_Y0, ELEVON_Y1 = 118.0, 214.0
ELEVON_CF = 0.24         # hinge at 76 % local chord

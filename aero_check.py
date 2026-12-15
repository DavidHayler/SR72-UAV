"""Vortex-lattice stability / trim study for the planform defined in geom.py.

Camber does not move the neutral point, so the VLM is run with a symmetric
section (planform + twist effects) and the S5010's own 2-D pitching moment
(from NeuralFoil) is added.  Prints NP, recommended CG and trimmed CL vs washout.
"""
import numpy as np
import aerosandbox as asb
import geom as g

CM_ROOT = +0.032   # MH78 @ 11.5 %, CL 0.2, Re 5e5 (NeuralFoil)
CM_TIP = -0.006    # S5010 @ 9.8 %, CL 0.2, Re 5e5 (NeuralFoil)


def section_cm0():
    """chord^2-weighted 2-D Cm0 of the blended sections (strip theory)."""
    y = np.linspace(0, g.HALF, 400)
    c = g.chord(y)
    b = g.af_blend(y)
    cm = CM_ROOT * (1 - b) + CM_TIP * b
    S = 2 * np.trapezoid(c, y)
    mac = 2 * np.trapezoid(c * c, y) / S
    return 2 * np.trapezoid(c * c * cm, y) / (S * mac)


CM0_AIRFOIL = section_cm0()
SM = 0.10                 # target static margin (fraction of MAC)


def airplane(washout):
    g.WASHOUT_DEG = washout
    ys = np.r_[np.linspace(0, 40, 9), np.linspace(50, g.HALF, 19)]
    xs = [asb.WingXSec(xyz_le=[float(g.x_le(y)) / 1e3, float(y) / 1e3, 0],
                       chord=float(g.chord(y)) / 1e3, twist=float(g.twist(y)),
                       airfoil=asb.Airfoil("naca0010")) for y in ys]
    w = asb.Wing(name="w", xsecs=xs, symmetric=True)
    return asb.Airplane(wings=[w], s_ref=w.area(), c_ref=w.mean_aerodynamic_chord(),
                        b_ref=w.span()), w


def vlm(ap, a):
    return asb.VortexLatticeMethod(ap, asb.OperatingPoint(velocity=18, alpha=a),
                                   spanwise_resolution=6, chordwise_resolution=10).run()


def study(verbose=True):
    ap, w = airplane(0)
    S, mac, b = w.area(), w.mean_aerodynamic_chord(), w.span()
    r1, r2 = vlm(ap, 2), vlm(ap, 6)
    x_np = -(r2["Cm"] - r1["Cm"]) / (r2["CL"] - r1["CL"]) * mac
    CLa = (r2["CL"] - r1["CL"]) / np.radians(4)
    x_cg = x_np - SM * mac
    out = dict(S=S, mac=mac, b=b, x_np=x_np * 1e3, x_cg=x_cg * 1e3, CLa=CLa, trims={})
    for wo in [0, 1, 2, 2.5, 3, 4, 5]:
        ap, _ = airplane(wo)
        r1, r2 = vlm(ap, 2), vlm(ap, 6)
        m = lambda r: r["Cm"] + r["CL"] * x_cg / mac + CM0_AIRFOIL
        m1, m2 = m(r1), m(r2)
        cl_trim = r1["CL"] - m1 * (r2["CL"] - r1["CL"]) / (m2 - m1)
        out["trims"][wo] = cl_trim
    if verbose:
        print(f"section Cm0 (MH78->S5010 blend) = {CM0_AIRFOIL:+.4f}")
        print(f"S = {S*1e2:.2f} dm^2   MAC = {mac*1e3:.0f} mm   AR = {b*b/S:.2f}")
        print(f"CL_alpha = {CLa:.2f} /rad   neutral point x = {out['x_np']:.0f} mm from nose")
        print(f"CG for {SM*100:.0f}% static margin: x = {out['x_cg']:.0f} mm from nose")
        for wo, c in out["trims"].items():
            print(f"  washout {wo:3.1f} deg -> trimmed CL (elevons neutral) = {c:+.3f}")
    return out


if __name__ == "__main__":
    o = study()
    rho = 1.225
    for m in [0.85, 1.0, 1.15]:
        for cl in [0.15, 0.25]:
            v = np.sqrt(2 * m * 9.81 / (rho * o["S"] * cl))
            print(f"mass {m:.2f} kg  wing loading {m*1e3/(o['S']*100):.0f} g/dm^2  CL {cl:.2f} -> {v:.1f} m/s")
        vs = np.sqrt(2 * m * 9.81 / (rho * o["S"] * 0.75))
        print(f"   approx stall (CLmax~0.75 for low-AR swept wing): {vs:.1f} m/s")

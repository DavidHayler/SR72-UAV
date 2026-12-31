"""Outer skin loft and true-normal offset inner skins as manifold3d solids."""
import functools
import numpy as np
import trimesh
from manifold3d import Manifold, Mesh
import geom as g

N_AF = len(g.skin_u())   # points per surface side (see geom.skin_u)


def to_manifold(verts, faces):
    tm = trimesh.Trimesh(verts, faces, process=True)
    trimesh.repair.fix_normals(tm)
    if tm.volume < 0:
        tm.invert()
    m = Manifold(Mesh(vert_properties=np.asarray(tm.vertices, np.float32),
                      tri_verts=np.asarray(tm.faces, np.uint32)))
    if m.status().name != "NoError" or m.is_empty():
        raise RuntimeError(f"bad manifold: {m.status()}")
    return m


def loft(rows, U, L):
    """rows: (R, P, 3) closed loops. U[k], L[k]: loop indices of the upper /
    lower point at the k-th chord fraction (used to triangulate end caps)."""
    R, P, _ = rows.shape
    V = rows.reshape(-1, 3)
    F = []
    for j in range(R - 1):
        a, b = j * P, (j + 1) * P
        for i in range(P):
            i2 = (i + 1) % P
            F += [[a + i, a + i2, b + i2], [a + i, b + i2, b + i]]
    for j, flip in [(0, False), (R - 1, True)]:
        o = j * P
        for k in range(len(U) - 1):
            t1 = [o + U[k], o + U[k + 1], o + L[k + 1]]
            t2 = [o + U[k], o + L[k + 1], o + L[k]]
            for t in (t1, t2):
                if len(set(t)) == 3:
                    F.append(t[::-1] if flip else t)
    return V, np.array(F)


def outer_rows():
    ys = g.span_stations()
    rows = np.array([g.station_points(y, u=g.skin_u()) for y in ys])
    n = N_AF
    U = [n - 1 - k for k in range(n)]          # upper: TE..LE stored first
    L = [n - 1] + [n - 1 + k for k in range(1, n)]
    return ys, rows, U, L


@functools.lru_cache(None)
def outer():
    ys, rows, U, L = outer_rows()
    return to_manifold(*loft(rows, U, L))


def _normals(rows):
    d_i = np.roll(rows, -1, 1) - np.roll(rows, 1, 1)
    d_j = np.gradient(rows, axis=0)
    nrm = np.cross(d_i, d_j)
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True) + 1e-12
    # make outward: upper-surface mid point of the centre row must point +z
    j0, i0 = rows.shape[0] // 2, N_AF // 2
    if nrm[j0, i0, 2] < 0:
        nrm = -nrm
    return nrm


@functools.lru_cache(None)
def inner(t, gmin=0.6, m=None, ymax=None):
    """Solid bounded by the outer skin offset inward by t (true 3-D normal
    offset). Where the airfoil is thinner than ~2t the cavity is clipped."""
    ys, rows, U, L = outer_rows()
    nrm = _normals(rows)
    off = rows - t * nrm
    n = N_AF
    u = g.skin_u()
    su = (u - u[0]) / (u[-1] - u[0])     # same spacing as the outer skin
    m = len(u)
    lim = (g.HALF - max(t, 1.2)) if ymax is None else ymax
    out_rows = []
    for j, y in enumerate(ys):
        if abs(y) > lim:
            continue
        up = off[j, [U[k] for k in range(n)]]
        lo = off[j, [L[k] for k in range(n)]]
        gap = up[:, 2] - lo[:, 2]
        k0 = int(np.argmax(gap))
        if gap[k0] < gmin + 0.5:
            continue
        a = k0
        while a > 0 and gap[a - 1] > gmin:
            a -= 1
        b = k0
        while b < n - 1 and gap[b + 1] > gmin:
            b += 1
        uu = u[a] + (u[b] - u[a]) * su
        UP = np.c_[[np.interp(uu, u, up[:, c]) for c in range(3)]].T
        LO = np.c_[[np.interp(uu, u, lo[:, c]) for c in range(3)]].T
        out_rows.append((y, np.vstack([UP[::-1], LO])))
    # keep the contiguous block around y = 0
    yv = np.array([r[0] for r in out_rows])
    rws = np.array([r[1] for r in out_rows])
    Ui = [m - 1 - k for k in range(m)]
    Li = [m + k for k in range(m)]
    return to_manifold(*loft(rws, Ui, Li))


if __name__ == "__main__":
    import time
    t0 = time.time()
    O = outer()
    print("outer vol cm3", O.volume() / 1e3, "bbox", O.bounding_box(), time.time() - t0)
    for t in [0.9, 3.0, 6.0]:
        I = inner(t)
        shell = O - I
        print(f"inner t={t}: vol {I.volume()/1e3:.1f} cm3  shell {shell.volume()/1e3:.1f} cm3  genus {shell.genus()}  {time.time()-t0:.1f}s")


def inner_from_rows(rows, U, L, t, keep=None, gmin=0.6, m=60):
    """True-normal inward offset of an arbitrary loft (rows of closed section
    loops with upper/lower index maps U, L). Rows listed in `keep` (default:
    all but the first and last) are offset; sections thinner than ~2t drop out
    from the thin end. Returns a manifold (or None)."""
    rows = np.asarray(rows, float)
    nrm = _normals(rows)
    off = rows - t * nrm
    n = len(U)
    u = g.cos_space(n)
    keep = range(1, len(rows) - 1) if keep is None else keep
    out = []
    for j in keep:
        up = off[j, U]
        lo = off[j, L]
        gap = np.einsum("ij,ij->i", up - lo, nrm[j, U])     # thickness along the local normal
        k0 = int(np.argmax(gap))
        if gap[k0] < gmin + 0.5:
            if out:
                break
            continue
        a = k0
        while a > 0 and gap[a - 1] > gmin:
            a -= 1
        b = k0
        while b < n - 1 and gap[b + 1] > gmin:
            b += 1
        uu = u[a] + (u[b] - u[a]) * g.cos_space(m)
        UP = np.c_[[np.interp(uu, u, up[:, c]) for c in range(3)]].T
        LO = np.c_[[np.interp(uu, u, lo[:, c]) for c in range(3)]].T
        out.append(np.vstack([UP[::-1], LO]))
    if len(out) < 2:
        return None
    Ui = [m - 1 - k for k in range(m)]
    Li = [m + k for k in range(m)]
    return to_manifold(*loft(np.array(out), Ui, Li))

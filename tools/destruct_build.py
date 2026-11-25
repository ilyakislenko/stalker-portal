r"""Cut a building out of a level into destructible pieces (engine E54, portal_mod_destruct).

  python -I tools/destruct_build.py [structure] [--preview]     (numpy, Pillow)

Reads the level's baked files from the user's own archives (tools/destruct_level.py), takes the building's render
triangles (its textures inside its box), rebuilds its solid as 10 cm voxels by winding numbers along the three axes
(robust to the columns running through the slabs), sorts the solid into columns, beams, slabs, walls and blocks, cuts
each kind into pieces of its own size along jagged (noise-displaced) cell borders, and writes for every piece:
  - a model: the original surfaces clipped to the piece (their textures and UVs) + caps and fracture faces where the
    original mesh has none (the piece's material texture, planar UVs), one rigid bone with its boxes;
  - its collision boxes (a greedy decomposition of its voxels), mass, strength;
and for the structure: the bonds between pieces (shared area, vertical / horizontal, its extents), the ground anchors,
capacities calibrated so the whole stands with a margin, and what to cut out of the level at load: the cform triangles
and the render triangles (normal and fast geometry) of the building.

Out: _gen/gamedata/meshes/portal_mod/destruct/<structure>/p####.ogf, _gen/gamedata/portal_mod/destruct/<level>.pmd,
     _gen/destruct_<structure>_*.png (previews).
"""
import argparse
import math
import struct
import sys
from collections import Counter, defaultdict, deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from destruct_level import Geom, Level, load_cform, load_gamemtl, unpack, visual_tris  # noqa: E402

GEN = ROOT / "_gen" / "gamedata"
R = 0.1  # voxel size, m

STRUCTURES = {
    # Wild Territory's construction site: the unfinished concrete frame by the tower crane (patrol paths
    # rostok_stroyka_himera_*). Two storeys of panels and a slab, the third only columns and beams, a brick shaft.
    "l06_stroyka": dict(
        level="l06_rostok",
        box=(-251.5, -0.6, 28.5, -208.5, 18.2, 65.0),  # world AABB, x0 y0 z0 x1 y1 z1
        ground=0.12,  # voxels below world y = ground stand on the ground
        textures=("ston\\ston_bort_j01", "ston\\ston_bordur_j03", "ston\\ston_beton_ch_01", "ston\\ston_beton_ch_12",
                  "ston\\ston_beton_ch_141", "ston\\ston_stena_04a", "ston\\ston_stena_06a", "ston\\ston_briks_ch",
                  "ston\\ston_reka_ch", "ston\\ston_stena_04d", "mtl\\mtl_rja_iov_01", "wood\\wood_doski_1",
                  "ston\\ston_beton_ch_09",  # the concrete stairs between the floors (they hung in the air once it fell)
                  "prop\\prop_governmentbox_1", "prop\\prop_dangerbox_2", "crete\\crete_schiffer2", "prop\\prop_door7"),
        # thin things and the boxes on its walls: not solid; a cluster of them rides on the piece it touches, and planks and
        # iron that touch none (the wooden ladder, the scaffold boards, the iron sheets over the ground) are pieces of their own
        solid_skip=("mtl\\mtl_rja_iov_01", "wood\\wood_doski_1", "prop\\prop_governmentbox_1", "prop\\prop_dangerbox_2",
                    "crete\\crete_schiffer2", "prop\\prop_door7"),
        free_pieces=("mtl\\mtl_rja_iov_01", "wood\\wood_doski_1"),
        near_only=("ston\\ston_beton_ch_09",),  # used 15 m off the frame too: only within the building's own extent
    ),
}

# material classes: gamemtl name, density kg/m3, fracture texture, hp per m3 of piece
MATERIALS = {
    "concrete": dict(mtl="materials\\concrete", density=2400.0, tex="ston\\ston_beton_ch_01", hp=1.0),
    "brick": dict(mtl="materials\\bricks", density=1800.0, tex="ston\\ston_briks_ch", hp=0.55),
    "wood": dict(mtl="materials\\wood", density=600.0, tex="wood\\wood_doski_1", hp=0.25),
}


def tex_material(tex):
    t = tex.lower()
    if "brik" in t or "kirpich" in t or "brick" in t:
        return "brick"
    if t.startswith("wood"):
        return "wood"
    return "concrete"


# ---------------------------------------------------------------------------------------------------------------- load
def load(st):
    lvname = st["level"]
    files = [f"levels\\{lvname}\\level", f"levels\\{lvname}\\level.geom", f"levels\\{lvname}\\level.geomx",
             f"levels\\{lvname}\\level.cform", "gamemtl.xr"]
    p_level, p_geom, p_geomx, p_cform, p_mtl = unpack(files)
    return Level(p_level), Geom(p_geom), Geom(p_geomx), load_cform(p_cform), load_gamemtl(p_mtl)


def inside_box(t, box):
    x0, y0, z0, x1, y1, z1 = box
    return ((t[..., 0] > x0) & (t[..., 0] < x1) & (t[..., 1] > y0) & (t[..., 1] < y1) & (t[..., 2] > z0) & (t[..., 2] < z1)).all(-1)


def select_render(lv, gm, gmx, st):
    """The building's render triangles: world tris, uvs, texture per tri, and per tri its (ib, first index offset)
    in level.geom and in level.geomx (the fast copy: the coincident triangle of the same visual's FASTPATH, or -1)."""
    box, texs = st["box"], set(t.lower() for t in st["textures"])
    T, UV, TX, TIB, TFIB = [], [], [], [], []

    def key(t):
        return tuple(sorted(tuple(np.round(q / 0.002).astype(np.int64).tolist()) for q in t))

    for i, v in enumerate(lv.visuals):
        if v["type"] not in (MT_NORMAL, MT_PROGRESSIVE) or "g" not in v:
            continue
        tex = lv.texture(i).lower()
        if tex not in texs:
            continue
        bb = v["bbox"]
        if bb[0] > box[3] or bb[3] < box[0] or bb[2] > box[5] or bb[5] < box[2]:
            continue
        tri, uv, offs, ib = visual_tris(lv, gm, i)
        ins = inside_box(tri, box)
        if not ins.any():
            continue
        T.append(tri[ins]); UV.append(uv[ins]); TX += [tex] * int(ins.sum())
        TIB += [(ib, int(o)) for o in offs[ins]]
        fast = {}
        if "fast" in v:
            ftri, _, foffs, fib = visual_tris(lv, gmx, i, "fast")
            fin = inside_box(ftri, box)
            fast = {key(t): (fib, int(o)) for t, o in zip(ftri[fin], foffs[fin])}
        TFIB += [fast.get(key(t), (-1, -1)) for t in tri[ins]]
    return np.concatenate(T), np.concatenate(UV), np.array(TX), TIB, TFIB


MT_NORMAL, MT_PROGRESSIVE = 0, 2


# ---------------------------------------------------------------------------------------------------------------- frame
def building_yaw(T):
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    a = np.linalg.norm(n, axis=1)
    ok = a > 1e-9
    n, a = n[ok] / a[ok, None], a[ok]
    hor = np.abs(n[:, 1]) < 0.1
    ang = np.degrees(np.arctan2(n[hor, 2], n[hor, 0])) % 90.0
    h, e = np.histogram(ang, bins=360, range=(0, 90), weights=a[hor])
    k = int(np.argmax(h))
    sel = (ang >= e[max(k - 1, 0)]) & (ang <= e[min(k + 2, 360)])
    return math.radians(float(np.average(ang[sel], weights=a[hor][sel])))


class Frame:
    """Building local frame: world = origin + x*ex + y*ey + z*ez (ex, ey, ez a proper rotation about y)."""

    def __init__(self, yaw, origin):
        c, s = math.cos(yaw), math.sin(yaw)
        self.ex, self.ey, self.ez = np.array([c, 0, s]), np.array([0, 1.0, 0]), np.array([-s, 0, c])
        self.M = np.stack([self.ex, self.ey, self.ez])  # rows
        self.origin = np.asarray(origin, np.float64)
        self.yaw = yaw

    def to_local(self, p):
        return (np.asarray(p) - self.origin) @ self.M.T

    def to_world(self, q):
        return np.asarray(q) @ self.M + self.origin

    def dir_world(self, d):
        return np.asarray(d) @ self.M


# ---------------------------------------------------------------------------------------------------------------- voxels
def rasterize_crossings(L, dims):
    """For each axis a: E[a] int16 (dims[a]+1, dims[b], dims[c]) = sum of sign(n_a) of the surfaces crossing the line
    through the cell centres (b, c) at boundary round(x_a / R). L: local tris in voxel units (already / R)."""
    E, X = [], []
    n = np.cross(L[:, 1] - L[:, 0], L[:, 2] - L[:, 0])
    for a in range(3):
        b, c = [k for k in range(3) if k != a]
        Ea = np.zeros((dims[a] + 1, dims[b], dims[c]), np.int16)
        xs = []
        for ti, (t, nn) in enumerate(zip(L, n)):
            if abs(nn[a]) < 1e-9:
                continue
            pb, pc = t[:, b], t[:, c]
            j0, j1 = int(math.floor(pb.min() - 0.5)), int(math.ceil(pb.max() - 0.5))
            k0, k1 = int(math.floor(pc.min() - 0.5)), int(math.ceil(pc.max() - 0.5))
            j0, k0 = max(j0, 0), max(k0, 0)
            j1, k1 = min(j1, dims[b] - 1), min(k1, dims[c] - 1)
            if j1 < j0 or k1 < k0:
                continue
            J, K = np.meshgrid(np.arange(j0, j1 + 1) + 0.5, np.arange(k0, k1 + 1) + 0.5, indexing="ij")
            # barycentric in the (b, c) projection, top-left style tie break by a tiny offset
            x0, y0 = pb[0], pc[0]
            x1, y1 = pb[1], pc[1]
            x2, y2 = pb[2], pc[2]
            den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(den) < 1e-12:
                continue
            Jx, Ky = J + 1e-4, K + 2e-4
            w0 = ((y1 - y2) * (Jx - x2) + (x2 - x1) * (Ky - y2)) / den
            w1 = ((y2 - y0) * (Jx - x2) + (x0 - x2) * (Ky - y2)) / den
            w2 = 1 - w0 - w1
            ins = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            if not ins.any():
                continue
            # crossing coordinate along a at the cell centre
            d = nn @ t[0]
            xa = (d - nn[b] * J[ins] - nn[c] * K[ins]) / nn[a]
            bi = np.clip(np.round(xa).astype(np.int64), 0, dims[a])
            jj, kk = (J[ins] - 0.5).astype(np.int64), (K[ins] - 0.5).astype(np.int64)
            np.add.at(Ea, (bi, jj, kk), int(np.sign(nn[a])))
            xs.append(np.stack([bi, jj, kk, np.full(len(bi), ti), np.full(len(bi), int(np.sign(nn[a])))], 1))
        E.append(Ea)
        X.append(np.concatenate(xs) if xs else np.zeros((0, 5), np.int64))
    return E, X


def solid_from_crossings(E, dims):
    votes = np.zeros(dims, np.int8)
    for a in range(3):
        Ea = np.clip(E[a], -1, 1).astype(np.int32)
        C = np.cumsum(Ea, axis=0)  # C[i] = sum over boundaries 0..i
        S = C[-1:]
        w_bwd = -C[:-1]  # voxel i: boundaries <= i are behind it
        w_fwd = S - C[:-1]
        closed = (S == 0)
        v = np.where(closed, np.where(w_bwd >= 1, 1, -1),
                     np.where((w_bwd >= 1) & (w_fwd >= 1), 1, np.where((w_bwd <= 0) & (w_fwd <= 0), -1, 0)))
        votes += np.moveaxis(v.astype(np.int8), 0, a)
    return votes > 0


def clean(solid):
    """Drop voxels with fewer than 2 solid face neighbours (rasterization speckle), fill single-voxel pits."""
    for _ in range(2):
        nb = np.zeros(solid.shape, np.int8)
        for a in range(3):
            for s in (1, -1):
                nb += np.roll(solid, s, axis=a)
        solid = (solid & (nb >= 2)) | (~solid & (nb >= 5))
    return solid


# ---------------------------------------------------------------------------------------------------------------- stage 1
def voxelize(st, T, TX):
    """Local frame + solid voxels. Returns frame, origin of the grid (local), dims, solid (bool), local tris (voxel units)."""
    skip = set(t.lower() for t in st.get("solid_skip", ()))
    keep = np.array([t not in skip for t in TX])
    yaw = building_yaw(T[keep])
    fr = Frame(yaw, (0.0, 0.0, 0.0))
    Lw = fr.to_local(T.reshape(-1, 3)).reshape(-1, 3, 3)
    lo = Lw[keep].reshape(-1, 3).min(0) - 2 * R
    hi = Lw[keep].reshape(-1, 3).max(0) + 2 * R
    lo = np.floor(lo / R) * R
    fr = Frame(yaw, fr.to_world(lo))  # grid origin at local (0,0,0)
    L = fr.to_local(T.reshape(-1, 3)).reshape(-1, 3, 3) / R
    dims = tuple(int(x) for x in np.ceil((hi - lo) / R))
    idx_keep = np.nonzero(keep)[0]
    E, X = rasterize_crossings(L[keep], dims)
    for x in X:
        x[:, 3] = idx_keep[x[:, 3]]  # back to indices into T
    solid = clean(solid_from_crossings(E, dims))
    return fr, dims, solid, L, keep, X


def slice_png(solid, path, axis=1, at=None, labels=None):
    k = solid.shape[axis] // 2 if at is None else at
    s = np.take(solid, k, axis=axis)
    if labels is not None:
        lab = np.take(labels, k, axis=axis)
        rng = np.random.default_rng(1)
        pal = rng.integers(60, 255, (int(labels.max()) + 2, 3)).astype(np.uint8)
        pal[0] = 0
        img = pal[np.where(s, lab + 1, 0)]
    else:
        img = np.where(s, 255, 0).astype(np.uint8)
    Image.fromarray(img).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(path)


# ---------------------------------------------------------------------------------------------------------------- stage 2
def voxel_materials(solid, X, TX):
    """Material class per solid voxel (0 concrete, 1 brick, 2 wood) from the surfaces next to it, spread inward."""
    names = list(MATERIALS)
    tcls = np.array([names.index(tex_material(t)) for t in TX])
    mat = np.full(solid.shape, -1, np.int8)
    for a, x in enumerate(X):
        b, c = [k for k in range(3) if k != a]
        for off in (-1, 0):
            i = x[:, 0] + off
            ok = (i >= 0) & (i < solid.shape[a])
            ijk = np.zeros((int(ok.sum()), 3), np.int64)
            ijk[:, a], ijk[:, b], ijk[:, c] = i[ok], x[ok, 1], x[ok, 2]
            sel = solid[tuple(ijk.T)]
            w = tuple(ijk[sel].T)
            np.maximum.at(mat, w, tcls[x[ok, 3][sel]].astype(np.int8))  # brick/wood win over concrete at mixed spots
    for _ in range(80):
        miss = solid & (mat < 0)
        if not miss.any():
            break
        for a in range(3):
            for sh in (1, -1):
                src = np.roll(mat, sh, axis=a)
                put = miss & (src >= 0) & (mat < 0)
                mat[put] = src[put]
    mat[solid & (mat < 0)] = 0
    return mat


def smooth_noise(shape, cell, seed, amp):
    """3 channels of smooth value noise (smoothstep over a coarse lattice of `cell` voxels), amplitude `amp` voxels."""
    rng = np.random.default_rng(seed)
    out = []
    ax = [np.arange(s) / cell for s in shape]
    i0 = [np.floor(a_).astype(np.int64) for a_ in ax]
    f = [a_ - np.floor(a_) for a_ in ax]
    f = [ff * ff * (3 - 2 * ff) for ff in f]
    for ch in range(3):
        g = rng.uniform(-1, 1, tuple(int(math.ceil(s / cell)) + 2 for s in shape)).astype(np.float32)
        v = np.zeros(shape, np.float32)
        for dx in (0, 1):
            wx = (f[0] if dx else 1 - f[0])[:, None, None]
            for dy in (0, 1):
                wy = (f[1] if dy else 1 - f[1])[None, :, None]
                for dz in (0, 1):
                    wz = (f[2] if dz else 1 - f[2])[None, None, :]
                    v += (wx * wy * wz).astype(np.float32) * g[np.ix_(i0[0] + dx, i0[1] + dy, i0[2] + dz)]
        out.append(v * amp)
    return out


CELL = {0: 2.0, 1: 0.8, 2: 1.0}  # Voronoi cell size per material, m


def cut_pieces(solid, mat, seed=7):
    """Piece label per voxel (-1 empty): Voronoi cells of jittered seeds per material, borders displaced by noise
    (coarse waviness + fine voxel roughness), split into connected parts, tiny parts merged into their neighbours."""
    rng = np.random.default_rng(seed)
    shape = solid.shape
    n1 = smooth_noise(shape, 6, seed + 1, 2.2)
    n2 = smooth_noise(shape, 2, seed + 2, 0.9)
    ijk = np.argwhere(solid)
    P = ijk.astype(np.float32) + 0.5
    for a in range(3):
        P[:, a] += n1[a][tuple(ijk.T)] + n2[a][tuple(ijk.T)]
    del n1, n2
    m = mat[tuple(ijk.T)]
    cell_id = np.full(len(ijk), -1, np.int64)
    base = 0
    for mc, size in CELL.items():
        sel = m == mc
        if not sel.any():
            continue
        cs = size / R
        Q = P[sel]
        gdim = (np.ceil(np.array(shape) / cs) + 3).astype(np.int64)
        seeds = ((np.stack(np.meshgrid(*[np.arange(g) for g in gdim], indexing="ij"), -1).reshape(-1, 3) - 1)
                 + rng.uniform(0.15, 0.85, (int(np.prod(gdim)), 3))) * cs
        G = np.floor(Q / cs).astype(np.int64) + 1
        best = np.full(len(Q), np.inf, np.float32)
        arg = np.zeros(len(Q), np.int64)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    g = np.clip(G + (dx, dy, dz), 0, gdim - 1)
                    sid = (g[:, 0] * gdim[1] + g[:, 1]) * gdim[2] + g[:, 2]
                    d = ((Q - seeds[sid]) ** 2).sum(1)
                    better = d < best
                    best[better], arg[better] = d[better], sid[better]
        cell_id[sel] = base + arg
        base += int(np.prod(gdim))
    lab = np.full(shape, -1, np.int64)
    lab[tuple(ijk.T)] = cell_id
    lab = split_components(lab)
    lab = merge_small(lab, min_vox=80)
    return lab


def split_components(lab):
    """Relabel so every label is one 6-connected component (min-label propagation with pointer jumping)."""
    shape = lab.shape
    flat = lab.ravel()
    idx = np.nonzero(flat >= 0)[0]
    strides = np.array((shape[1] * shape[2], shape[2], 1))
    pairs = []
    for a in range(3):
        sl0 = [slice(None)] * 3
        sl1 = [slice(None)] * 3
        sl0[a] = slice(0, -1)
        sl1[a] = slice(1, None)
        A = lab[tuple(sl0)]
        B = lab[tuple(sl1)]
        w = np.argwhere((A >= 0) & (A == B))
        i0 = (w * strides).sum(1)
        pairs.append(np.stack([i0, i0 + strides[a]], 1))
    pairs = np.concatenate(pairs)
    comp = np.arange(flat.size, dtype=np.int64)
    a, b = pairs[:, 0], pairs[:, 1]
    while True:
        m = np.minimum(comp[a], comp[b])
        if not ((comp[a] != m) | (comp[b] != m)).any():
            break
        np.minimum.at(comp, a, m)
        np.minimum.at(comp, b, m)
        comp = comp[comp]
    out = np.full(flat.size, -1, np.int64)
    _, inv = np.unique(comp[idx], return_inverse=True)
    out[idx] = inv
    return out.reshape(shape)


def adjacency(lab):
    """Shared face counts between labels: dict (a, b) a<b -> counts per axis (np array of 3)."""
    adj = defaultdict(lambda: np.zeros(3, np.int64))
    M = int(lab.max()) + 1
    for ax in range(3):
        sl0 = [slice(None)] * 3
        sl1 = [slice(None)] * 3
        sl0[ax] = slice(0, -1)
        sl1[ax] = slice(1, None)
        A = lab[tuple(sl0)].ravel()
        B = lab[tuple(sl1)].ravel()
        d = (A >= 0) & (B >= 0) & (A != B)
        lo, hi = np.minimum(A[d], B[d]), np.maximum(A[d], B[d])
        u, c = np.unique(lo * M + hi, return_counts=True)
        for k, cnt in zip(u.tolist(), c.tolist()):
            adj[(k // M, k % M)][ax] += cnt
    return adj


def merge_small(lab, min_vox):
    for _ in range(8):
        cnt = np.bincount(lab[lab >= 0].ravel())
        small = set(np.nonzero(cnt < min_vox)[0].tolist())
        if not small:
            break
        adj = adjacency(lab)
        best = {}
        for (a, b), f in adj.items():
            n = int(f.sum())
            for s_, o in ((a, b), (b, a)):
                if s_ in small and cnt[o] >= cnt[s_] and (s_ not in best or n > best[s_][1]):
                    best[s_] = (o, n)
        if not best:
            break
        remap = np.arange(len(cnt))
        for s_, (o, _) in best.items():
            remap[s_] = o
        for _ in range(10):
            remap = remap[remap]
        m = lab >= 0
        lab[m] = remap[lab[m]]
        _, inv = np.unique(lab[m], return_inverse=True)
        lab[m] = inv
    return lab


# ---------------------------------------------------------------------------------------------------------------- stage 3
def tri_uv_maps(T, UV):
    """Affine uv = A p + b per triangle (world p), constant along the triangle's normal."""
    e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    n = np.cross(e1, e2)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    Mx = np.stack([e1, e2, n], axis=2)
    D = np.stack([UV[:, 1] - UV[:, 0], UV[:, 2] - UV[:, 0], np.zeros((len(T), 2))], axis=2)
    ok = np.abs(np.linalg.det(Mx)) > 1e-10
    A = np.zeros((len(T), 2, 3))
    A[ok] = D[ok] @ np.linalg.inv(Mx[ok])
    b = UV[:, 0] - np.einsum("nij,nj->ni", A, T[:, 0])
    return A, b


class CrossLookup:
    """Which original triangle crosses a voxel face: (axis, boundary, j, k, outward sign) -> triangle index."""

    def __init__(self, X, dims):
        self.dims, self.keys, self.tri = dims, [], []
        for a, x in enumerate(X):
            key = self._key(a, x[:, 0], x[:, 1], x[:, 2], x[:, 4])
            o = np.argsort(key, kind="stable")
            self.keys.append(key[o])
            self.tri.append(x[o, 3])

    def _key(self, a, bi, j, k, sgn):
        b, c = [q for q in range(3) if q != a]
        return ((bi * self.dims[b] + j) * self.dims[c] + k) * 2 + (sgn > 0)

    def find(self, a, bi, j, k, sgn):
        out = np.full(len(bi), -1, np.int64)
        if not len(self.keys[a]):
            return out
        for d in (0, -1, 1, -2, 2):
            need = np.nonzero(out < 0)[0]
            if not len(need):
                break
            bb = np.clip(bi[need] + d, 0, self.dims[a])
            key = self._key(a, bb, j[need], k[need], sgn if np.isscalar(sgn) else sgn[need])
            pos = np.minimum(np.searchsorted(self.keys[a], key), len(self.keys[a]) - 1)
            hit = self.keys[a][pos] == key
            out[need[hit]] = self.tri[a][pos[hit]]
        return out


def greedy_rects(g, u, v):
    """Merge unit faces (group g, in-plane cell u, v) into rectangles: runs along u, then equal runs along v.
    Returns arrays g, u0, u1 (inclusive), v0, v1 (inclusive)."""
    if not len(g):
        z = np.zeros(0, np.int64)
        return z, z, z, z, z
    o = np.lexsort((u, v, g))
    g, u, v = g[o], u[o], v[o]
    start = np.ones(len(g), bool)
    start[1:] = (g[1:] != g[:-1]) | (v[1:] != v[:-1]) | (u[1:] != u[:-1] + 1)
    rid = np.cumsum(start) - 1
    rg, rv, ru0 = g[start], v[start], u[start]
    ru1 = np.zeros(len(rg), np.int64)
    np.maximum.at(ru1, rid, u)
    o = np.lexsort((rv, ru1, ru0, rg))
    rg, rv, ru0, ru1 = rg[o], rv[o], ru0[o], ru1[o]
    start = np.ones(len(rg), bool)
    start[1:] = (rg[1:] != rg[:-1]) | (ru0[1:] != ru0[:-1]) | (ru1[1:] != ru1[:-1]) | (rv[1:] != rv[:-1] + 1)
    sid = np.cumsum(start) - 1
    v1 = np.zeros(int(sid[-1]) + 1, np.int64)
    np.maximum.at(v1, sid, rv)
    return rg[start], ru0[start], ru1[start], rv[start], v1


def piece_faces(lab):
    """Every voxel face of a piece that borders another label or empty space: per (axis, sign) arrays of
    voxel ijk, own label, neighbour label (-1 empty)."""
    out = []
    for a in range(3):
        for sgn in (1, -1):
            nb = np.full(lab.shape, -1, np.int64)
            src = [slice(None)] * 3
            dst = [slice(None)] * 3
            if sgn > 0:
                dst[a], src[a] = slice(0, -1), slice(1, None)
            else:
                dst[a], src[a] = slice(1, None), slice(0, -1)
            nb[tuple(dst)] = lab[tuple(src)]
            f = (lab >= 0) & (nb != lab)
            ijk = np.argwhere(f)
            out.append((a, sgn, ijk, lab[f], nb[f]))
    return out


FRACTURE_TILE = 1.6  # m per texture repeat on fracture faces


def build_meshes(fr, lab, mat, X, T, UV, TX, dims, riding):
    """Per piece: render children {texture: (P local-to-pivot, N, UV, tris)} and collision quads (world).
    riding: list of (piece, tri index) original triangles attached whole."""
    npc = int(lab.max()) + 1
    ijk_all = np.argwhere(lab >= 0)
    labs = lab[tuple(ijk_all.T)]
    cnt = np.bincount(labs, minlength=npc)
    cen = np.zeros((npc, 3))
    for a in range(3):
        cen[:, a] = np.bincount(labs, weights=ijk_all[:, a] + 0.5, minlength=npc) / np.maximum(cnt, 1)
    pivot_local = cen * R  # building-local metres
    A, B = tri_uv_maps(T, UV)
    texnames = sorted(set(TX) | {MATERIALS[m]["tex"] for m in MATERIALS})
    tex_id = {t: i for i, t in enumerate(texnames)}
    tri_tex = np.array([tex_id[t] for t in TX])
    # map ids: identical (texture, A, b) share one id so their faces merge
    mk = np.concatenate([tri_tex[:, None], np.round(A.reshape(-1, 6), 4) * 1e4, np.round(B, 3) * 1e3], 1).astype(np.int64)
    _, map_id = np.unique(mk, axis=0, return_inverse=True)
    map_id = map_id.ravel()
    map_rep = {}
    for ti, m in enumerate(map_id.tolist()):
        map_rep.setdefault(m, ti)
    look = CrossLookup(X, dims)
    mat_names = list(MATERIALS)
    piece_mat = np.zeros(npc, np.int64)
    np.maximum.at(piece_mat, labs, mat[tuple(ijk_all.T)].astype(np.int64))  # brick wins
    render = defaultdict(lambda: defaultdict(lambda: [[], [], [], []]))  # piece -> tex -> P N UV idx
    coll = defaultdict(list)  # piece -> list of quads (4x3 world)
    for a, sgn, ijk, own, nbl in piece_faces(lab):
        b, c = [q for q in range(3) if q != a]
        plane = ijk[:, a] + (1 if sgn > 0 else 0)
        tri = np.full(len(own), -1, np.int64)
        surf = nbl < 0
        tri[surf] = look.find(a, plane[surf], ijk[surf, b], ijk[surf, c], sgn)
        # texture key: map id of the crossing triangle, else -1 - material (fracture / unknown)
        tkey = np.where(tri >= 0, map_id[np.maximum(tri, 0)], -1 - piece_mat[own])
        for kind in ("render", "coll"):
            if kind == "render":
                gkey = np.stack([own, plane, tkey], 1)
            else:
                gkey = np.stack([own, plane], 1)
            ug, gid = np.unique(gkey, axis=0, return_inverse=True)
            gid = gid.ravel()
            rg, u0, u1, v0, v1 = greedy_rects(gid, ijk[:, b], ijk[:, c])
            # corners in voxel units, wound so that (p1-p0)x(p2-p0) points along +sgn on axis a
            q = np.zeros((len(rg), 4, 3))
            q[:, :, a] = ug[rg, 1][:, None]
            cb = np.stack([u0, u1 + 1, u1 + 1, u0], 1)
            cc = np.stack([v0, v0, v1 + 1, v1 + 1], 1)
            q[:, :, b], q[:, :, c] = cb, cc
            e = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[:, a]
            flip = (e * sgn) < 0
            q[flip] = q[flip][:, ::-1]
            qw = fr.to_world(q.reshape(-1, 3) * R).reshape(-1, 4, 3)
            for r in range(len(rg)):
                pc = int(ug[rg[r], 0])
                if kind == "coll":
                    coll[pc].append(qw[r])
                    continue
                tk = int(ug[rg[r], 2])
                Pl = q[r] * R - pivot_local[pc]
                N = np.zeros((4, 3))
                N[:, a] = sgn
                if tk >= 0:
                    ti = map_rep[tk]
                    uv = qw[r] @ A[ti].T + B[ti]
                    tex = TX[ti]
                else:
                    mname = mat_names[-1 - tk]
                    tex = MATERIALS[mname]["tex"]
                    loc = q[r] * R
                    uv = np.stack([loc[:, b] + 0.37 * loc[:, a], loc[:, c] - 0.21 * loc[:, a]], 1) / FRACTURE_TILE
                ch = render[pc][tex]
                base = sum(len(x) for x in ch[0])
                ch[0].append(Pl); ch[1].append(N); ch[2].append(uv)
                ch[3].append(np.array([[0, 1, 2], [0, 2, 3]]) + base)
    for pc, ti in riding:
        tw = T[ti]
        Pl = fr.to_local(tw) - pivot_local[pc]
        n = np.cross(Pl[1] - Pl[0], Pl[2] - Pl[0])
        n /= max(np.linalg.norm(n), 1e-12)
        ch = render[pc][TX[ti]]
        base = sum(len(x) for x in ch[0])
        ch[0].append(Pl); ch[1].append(np.repeat(n[None], 3, 0)); ch[2].append(UV[ti])
        ch[3].append(np.array([[0, 1, 2]]) + base)
    return pivot_local, cnt, piece_mat, render, coll


def piece_boxes(vox, lab=None, own=-1, max_boxes=4, fill=0.8):
    """Greedy boxes (voxel index ranges [lo, hi)) covering a piece: grow from the voxel nearest the uncovered
    centroid while each new layer is >= fill solid and holds no voxel of another piece."""
    lo = vox.min(0)
    sh = vox.max(0) - lo + 1
    g = np.zeros(sh, bool)
    g[tuple((vox - lo).T)] = True
    other = np.zeros(sh, bool)
    if lab is not None:
        sub = lab[tuple(slice(lo[k], lo[k] + sh[k]) for k in range(3))]
        other = (sub >= 0) & (sub != own)
    rem = g.copy()
    total = int(g.sum())
    boxes = []
    while len(boxes) < max_boxes and rem.sum() > 0.12 * total:
        pts = np.argwhere(rem)
        s = pts[np.argmin(((pts - pts.mean(0)) ** 2).sum(1))]
        b0, b1 = s.copy(), s.copy()
        grow = True
        while grow:
            grow = False
            for ax in range(3):
                for d in (-1, 1):
                    n0, n1 = b0.copy(), b1.copy()
                    if d < 0:
                        n0[ax] -= 1
                    else:
                        n1[ax] += 1
                    if n0[ax] < 0 or n1[ax] >= sh[ax]:
                        continue
                    sl = [slice(n0[k], n1[k] + 1) for k in range(3)]
                    sl[ax] = slice(n0[ax], n0[ax] + 1) if d < 0 else slice(n1[ax], n1[ax] + 1)
                    if g[tuple(sl)].mean() >= fill and not other[tuple(sl)].any():
                        b0, b1, grow = n0, n1, True
        boxes.append((b0 + lo, b1 + lo + 1))
        rem[tuple(slice(b0[k], b1[k] + 1) for k in range(3))] = False
    return boxes


def bonds_of(lab):
    """Contacts between pieces: (a, b) -> [faces along y, faces along x/z, sum of contact points (voxel units)]."""
    M = int(lab.max()) + 1
    acc = {}
    for ax in range(3):
        sl0 = [slice(None)] * 3
        sl1 = [slice(None)] * 3
        sl0[ax] = slice(0, -1)
        sl1[ax] = slice(1, None)
        A_ = lab[tuple(sl0)]
        B_ = lab[tuple(sl1)]
        d = (A_ >= 0) & (B_ >= 0) & (A_ != B_)
        w = np.argwhere(d).astype(np.float64) + 0.5
        w[:, ax] += 0.5
        av, bv = A_[d], B_[d]
        lo, hi = np.minimum(av, bv), np.maximum(av, bv)
        key = lo * M + hi
        u, inv = np.unique(key, return_inverse=True)
        cntk = np.bincount(inv)
        ps = np.stack([np.bincount(inv, weights=w[:, k]) for k in range(3)], 1)
        for kk, n, p in zip(u.tolist(), cntk.tolist(), ps):
            e = acc.setdefault((kk // M, kk % M), [0, 0, np.zeros(3)])
            e[0 if ax == 1 else 1] += n
            e[2] += p
    return acc


def tri_clusters(T, idx, link=0.03):
    """Clusters of the triangles T[idx] (lists of indices into T): shared corners (within `link` m), then clusters whose
    boxes touch (within `link`) - a ladder's rungs join its rails, a scaffold's boards one another."""
    idx = np.asarray(idx)
    if len(idx) == 0:
        return []
    q = np.round(T[idx] / link).astype(np.int64)
    parent = list(range(len(idx)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    owner = {}
    for k, t in enumerate(q):
        for v in map(tuple, t):
            if v in owner:
                ra, rb = find(k), find(owner[v])
                if ra != rb:
                    parent[ra] = rb
            else:
                owner[v] = k
    groups = defaultdict(list)
    for k in range(len(idx)):
        groups[find(k)].append(k)
    cl = [np.array(g) for g in groups.values()]
    while True:
        lo = np.array([T[idx[g]].reshape(-1, 3).min(0) for g in cl]) - link
        hi = np.array([T[idx[g]].reshape(-1, 3).max(0) for g in cl]) + link
        merged = False
        for a in range(len(cl)):
            ov = np.nonzero(((lo[a] <= hi) & (hi[a] >= lo)).all(1))[0]
            ov = ov[ov > a]
            if len(ov):
                b = int(ov[0])
                cl[a] = np.concatenate([cl[a], cl[b]])
                del cl[b]
                merged = True
                break
        if not merged:
            break
    return [idx[g] for g in cl]


def surface_mask(fr, dims, tris, dil, per_m2=250.0):
    """Voxels (building grid) that the surfaces of `tris` (world) pass through, grown by `dil` voxels."""
    m = np.zeros(dims, bool)
    rng = np.random.default_rng(3)
    for t in tris:
        area = 0.5 * np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0]))
        P = rng.dirichlet((1.0, 1.0, 1.0), int(np.clip(area * per_m2, 6, 3000))) @ t
        Lp = np.floor(fr.to_local(P) / R).astype(np.int64)
        ok = ((Lp >= 0) & (Lp < np.array(dims))).all(1)
        m[tuple(Lp[ok].T)] = True
    for _ in range(dil):
        d2 = m.copy()
        for a in range(3):
            d2 |= np.roll(m, 1, axis=a) | np.roll(m, -1, axis=a)
        m = d2
    return m


def render_in_box(lv, gm, box, skip_textures):
    """World triangles of every visual in the box (any shader, the terrain too) but those with skip_textures."""
    skip = set(t.lower() for t in skip_textures)
    out = []
    for i, v in enumerate(lv.visuals):
        if v["type"] not in (MT_NORMAL, MT_PROGRESSIVE) or "g" not in v or lv.texture(i).lower() in skip:
            continue
        bb = v["bbox"]
        if bb[0] > box[3] or bb[3] < box[0] or bb[2] > box[5] or bb[5] < box[2]:
            continue
        tri = visual_tris(lv, gm, i)[0]
        ins = inside_box(tri, (box[0] - 1, box[1] - 1, box[2] - 1, box[3] + 1, box[4] + 1, box[5] + 1))
        if ins.any():
            out.append(tri[ins])
    return np.concatenate(out) if out else np.zeros((0, 3, 3))


def cform_cut_surface(fr, cform, dims, cut_tris, kept_tris, box, already):
    """Collision triangles left lying on what is no longer drawn - on the building's cut render surfaces and on nothing
    that stays drawn - are invisible walls and floors once it falls (1390 of them, 1040 m2: floors up the frame, the
    ground floor's walls, the iron beams' metal, the planks' wood). The floors at the ground's level stay (under the
    ground floor's slab there is no ground of the level's own)."""
    V, I, M = cform
    cut_mask = surface_mask(fr, dims, cut_tris, 3)
    kept_mask = surface_mask(fr, dims, kept_tris, 2)
    tri = V[I].astype(np.float64)
    region = inside_box(tri, (box[0] - 0.5, box[1] - 0.5, box[2] - 0.5, box[3] + 0.5, box[4] + 0.5, box[5] + 0.5))
    keep_c = np.ones(len(I), bool)
    keep_c[already] = False
    rng = np.random.default_rng(7)
    extra = []
    for t in np.nonzero(region & keep_c)[0]:
        T3 = tri[t]
        n = np.cross(T3[1] - T3[0], T3[2] - T3[0])
        area = 0.5 * np.linalg.norm(n)
        if area < 1e-5:
            continue
        if abs(n[1]) / (2 * area) > 0.7 and T3[:, 1].min() < box[1] + 2.0:
            continue
        ns = int(np.clip(area / 0.01, 12, 400))
        Lp = np.floor(fr.to_local(rng.dirichlet((1.0, 1.0, 1.0), ns) @ T3) / R).astype(np.int64)
        ok = ((Lp >= 0) & (Lp < np.array(dims))).all(1)
        if ok.sum() < 0.5 * ns:
            continue
        sel = tuple(Lp[ok].T)
        if cut_mask[sel].mean() >= 0.8 and kept_mask[sel].mean() < 0.3:
            extra.append(t)
    return np.array(extra, np.int64)


THIN = {"wood": (0.04, 600.0, 0.04), "metal": (0.005, 7800.0, 0.05)}  # thickness, density, the thickness for hit points


def box_quads(lo, hi):
    """The 6 faces of a box (local), each 4 corners wound so (p1 - p0) x (p2 - p0) points out."""
    q = []
    for a in range(3):
        b, c = [k for k in range(3) if k != a]
        for sgn, x in ((-1, lo[a]), (1, hi[a])):
            f = np.zeros((4, 3))
            f[:, a] = x
            f[:, b] = [lo[b], hi[b], hi[b], lo[b]]
            f[:, c] = [lo[c], lo[c], hi[c], hi[c]]
            if np.cross(f[1] - f[0], f[2] - f[0])[a] * sgn < 0:
                f = f[::-1]
            q.append(f)
    return np.array(q)


def thin_pieces(fr, T, UV, TX, clusters, lab, box):
    """Planks and iron that touch no piece of the building: a piece each - its own triangles drawn, a box for the
    collision and the body, bonded to the pieces within 0.3 m of it (vertical when it rests on them or hangs under
    them) and to each other; one that reaches the ground stands on it. Clusters lying on the ground stay the level's."""
    dims = lab.shape
    dl = lab.copy()
    for _ in range(3):
        for ax in range(3):
            for sh in (1, -1):
                src = np.roll(dl, sh, axis=ax)
                put = (dl < 0) & (src >= 0)
                dl[put] = src[put]
    ijk_all = np.argwhere(lab >= 0)
    labs = lab[tuple(ijk_all.T)]
    cnt = np.bincount(labs)
    cen = np.stack([np.bincount(labs, weights=ijk_all[:, a] + 0.5) for a in range(3)], 1) / cnt[:, None] * R
    ground = box[1] + 0.6
    rng = np.random.default_rng(11)
    out = []
    for idx in clusters:
        tw = T[idx]
        Pw = tw.reshape(-1, 3)
        if Pw[:, 1].max() < ground + 0.35:
            continue  # lies on the ground: stays the level's
        loc = fr.to_local(Pw).reshape(-1, 3, 3)
        areas = 0.5 * np.linalg.norm(np.cross(loc[:, 1] - loc[:, 0], loc[:, 2] - loc[:, 0]), axis=1)
        area = float(areas.sum())
        kind = "wood" if all(TX[i].startswith("wood") for i in idx) else "metal"
        thick, dens, hp_thick = THIN[kind]
        lo, hi = loc.reshape(-1, 3).min(0), loc.reshape(-1, 3).max(0)
        grow = np.maximum(0.06 - (hi - lo), 0) * 0.5
        lo, hi = lo - grow, hi + grow
        pivot = (loc.mean(1) * areas[:, None]).sum(0) / max(area, 1e-9)
        children = defaultdict(lambda: [[], [], [], []])
        for i, t in zip(idx, loc):
            Pl = t - pivot
            n = np.cross(Pl[1] - Pl[0], Pl[2] - Pl[0])
            n /= max(np.linalg.norm(n), 1e-12)
            ch = children[TX[i]]
            base = sum(len(x) for x in ch[0])
            ch[0].append(Pl); ch[1].append(np.repeat(n[None], 3, 0)); ch[2].append(UV[i])
            ch[3].append(np.array([[0, 1, 2]]) + base)
        # contacts: points on its surface within 0.3 m of a piece
        contact = defaultdict(lambda: [0, 0, np.zeros(3)])
        for t, a in zip(loc, areas):
            P = rng.dirichlet((1.0, 1.0, 1.0), int(np.clip(a * 400, 3, 400))) @ t
            V_ = np.floor(P / R).astype(np.int64)
            ok = ((V_ >= 0) & (V_ < np.array(dims))).all(1)
            for p, v in zip(P[ok], V_[ok]):
                pc = int(dl[tuple(v)])
                if pc >= 0:
                    c = contact[pc]
                    d = pivot - cen[pc]
                    c[0 if abs(d[1]) > np.hypot(d[0], d[2]) else 1] += 1
                    c[2] += p / R
        out.append(dict(idx=np.asarray(idx), children=children, pivot=pivot, lo=lo, hi=hi, area=area, kind=kind,
                        mass=area * thick * dens, vol=area * hp_thick, contact=contact,
                        anchor=0.05 if Pw[:, 1].min() < ground + 0.15 or not contact else 0.0))
        # (one touching nothing of the building - iron sheets on posts the level has as something else - stands as
        # it stood: shot to pieces it goes, the building's fall does not take it)
    # thin pieces touching each other (boxes within 0.1 m)
    for a in range(len(out)):
        for b in range(a + 1, len(out)):
            A_, B_ = out[a], out[b]
            if ((A_["lo"] - 0.1 <= B_["hi"]) & (A_["hi"] + 0.1 >= B_["lo"])).all():
                lo_, hi_ = np.maximum(A_["lo"], B_["lo"]), np.minimum(A_["hi"], B_["hi"])
                A_.setdefault("touch", []).append((b, (lo_ + hi_) * 0.5 / R))
    return out


GROUND_PAD = 40  # rows of 0.1 m under the box's bottom that ground_surfaces keeps


def ground_surfaces(fr, cform, keep_tri, dims, mtls):
    """The level's surfaces facing up (cform, not cut out) by local voxel column and row: S[x, row + GROUND_PAD, z]
    (row = floor of the local height in voxels), and the lowest of them in each column (local voxels, or +inf) - the
    ground. (It was the highest one only, so a piece anywhere under the crane's jib or the hall's roof counted as
    standing on the ground: 208 of 293 anchors were 3-13 m up and the frames above them never fell.)"""
    V, I, M = cform
    S = np.zeros((dims[0], dims[1] + GROUND_PAD + 1, dims[2]), bool)
    low = np.full((dims[0], dims[2]), np.inf)
    tris = V[I[keep_tri]].astype(np.float64)
    L = fr.to_local(tris.reshape(-1, 3)).reshape(-1, 3, 3) / R
    n = np.cross(L[:, 1] - L[:, 0], L[:, 2] - L[:, 0])
    nn = np.linalg.norm(n, axis=1)
    up = n[:, 1] / np.maximum(nn, 1e-12)
    for t, nv, u_ in zip(L, n, up):
        if u_ < 0.3:
            continue  # facing up only (the cform's winding: cross(v1 - v0, v2 - v0) points out) - a ceiling holds nothing
        px, pz = t[:, 0], t[:, 2]
        j0, j1 = max(int(math.floor(px.min())), 0), min(int(math.ceil(px.max())), dims[0] - 1)
        k0, k1 = max(int(math.floor(pz.min())), 0), min(int(math.ceil(pz.max())), dims[2] - 1)
        if j1 < j0 or k1 < k0:
            continue
        J, K = np.meshgrid(np.arange(j0, j1 + 1) + 0.5, np.arange(k0, k1 + 1) + 0.5, indexing="ij")
        x0, y0, x1, y1, x2, y2 = px[0], pz[0], px[1], pz[1], px[2], pz[2]
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-12:
            continue
        w0 = ((y1 - y2) * (J - x2) + (x2 - x1) * (K - y2)) / den
        w1 = ((y2 - y0) * (J - x2) + (x0 - x2) * (K - y2)) / den
        w2 = 1 - w0 - w1
        ins = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
        if not ins.any():
            continue
        h = w0[ins] * t[0, 1] + w1[ins] * t[1, 1] + w2[ins] * t[2, 1]
        jj, kk = (J[ins] - 0.5).astype(np.int64), (K[ins] - 0.5).astype(np.int64)
        np.minimum.at(low, (jj, kk), h)
        rows = np.floor(h).astype(np.int64) + GROUND_PAD
        ok = (rows >= 0) & (rows < S.shape[1])
        S[jj[ok], rows[ok], kk[ok]] = True
    return S, low


def cform_cut(fr, cform, solid, mtls, box):
    """Level collision triangles that belong to the building: all three corners within 2 voxels of its solid,
    material concrete / bricks / wood."""
    V, I, M = cform
    names = {k: v for k, v in mtls.items()}
    want = {k for k, v in names.items() if v in ("materials\\concrete", "materials\\bricks", "materials\\wood",
                                                  "materials\\wooden_board", "objects\\concrete_box")}
    tri = V[I].astype(np.float64)
    near = inside_box(tri, (box[0] - 1, box[1] - 1, box[2] - 1, box[3] + 1, box[4] + 1, box[5] + 1))
    cand = np.nonzero(near & np.isin(M, list(want)))[0]
    dil = solid.copy()
    for _ in range(2):
        d2 = dil.copy()
        for a in range(3):
            d2 |= np.roll(dil, 1, axis=a) | np.roll(dil, -1, axis=a)
        dil = d2
    L = np.floor(fr.to_local(tri[cand].reshape(-1, 3)) / R).astype(np.int64)
    ok = ((L >= 0) & (L < np.array(solid.shape))).all(1)
    inside = np.zeros(len(L), bool)
    inside[ok] = dil[tuple(L[ok].T)]
    inside = inside.reshape(-1, 3).all(1)
    # the building's own floors as big triangles reach past its voxels at a corner or two (up to 21 m over a slab:
    # 206 of them, 218 m2, stayed - invisible floors in the air once the slabs fell, and the pieces over them counted
    # as standing on the ground): cut too when 85% of the triangle lies within 0.4 m of the building (the collision's
    # beams are simplified boxes, off the drawn ones by up to that), never at the ground's level
    dil4 = dil.copy()
    for _ in range(2):
        d2 = dil4.copy()
        for a in range(3):
            d2 |= np.roll(dil4, 1, axis=a) | np.roll(dil4, -1, axis=a)
        dil4 = d2
    rng = np.random.default_rng(7)
    extra = []
    for t in cand[~inside]:
        T3 = tri[t]
        if T3[:, 1].min() < box[1] + 2.0:
            continue
        area = 0.5 * np.linalg.norm(np.cross(T3[1] - T3[0], T3[2] - T3[0]))
        ns = int(np.clip(area / 0.01, 12, 400))
        P = rng.dirichlet((1.0, 1.0, 1.0), ns) @ T3
        Lp = np.floor(fr.to_local(P) / R).astype(np.int64)
        okp = ((Lp >= 0) & (Lp < np.array(solid.shape))).all(1)
        if dil4[tuple(Lp[okp].T)].sum() >= 0.85 * ns:
            extra.append(t)
    print(f"cform: {int(inside.sum())} triangles on the building by their corners, {len(extra)} more by their surface")
    return np.concatenate([cand[inside], np.array(extra, dtype=cand.dtype)])


# ---------------------------------------------------------------------------------------------------------------- output
def write_piece_ogf(path, children, box_lo, box_hi, mass, bound=None):
    """MT_SKELETON_RIGID with one bone, a child per texture (VF_1L vertices, 'models\\model'; a key (texture, shader) for
    another shader - E57's props keep their own). `bound`: more points the headers' box and sphere take in (E56: a dent's
    bowl has its centre - where its light is traced - out of the wall)."""
    from p2_gun_ogf import (OGF_HEADER, OGF_TEXTURE, OGF_VERTICES, OGF_INDICES, OGF_CHILDREN, OGF_S_BONE_NAMES,
                            OGF_S_IKDATA, MT_SKELETON_GEOMDEF_ST, chunk, sz, header)
    from bullet_ogf import tangents
    MT_SKELETON_RIGID, VF_1L = 10, 0x12071980
    kids = b""
    allP = []
    for ci, (key, (P, N, UV, idx)) in enumerate(sorted(children.items())):
        tex, shd = key if isinstance(key, tuple) else (key, "models\\model")
        P, N, UV = np.concatenate(P), np.concatenate(N), np.concatenate(UV)
        idx = np.concatenate(idx)
        assert len(P) < 65536, (path, tex, len(P))
        Tn, Bn = tangents(P, N, UV, idx)
        rows = np.zeros(len(P), dtype=[("p", "<f4", 3), ("n", "<f4", 3), ("t", "<f4", 3), ("b", "<f4", 3),
                                       ("uv", "<f4", 2), ("bone", "<u4")])
        rows["p"], rows["n"], rows["t"], rows["b"], rows["uv"] = P, N, Tn, Bn, UV
        verts = struct.pack("<II", VF_1L, len(P)) + rows.tobytes()
        ib = struct.pack("<I", idx.size) + idx.astype("<u2").tobytes()
        child = chunk(OGF_HEADER, header(MT_SKELETON_GEOMDEF_ST, P if bound is None else np.concatenate([P, bound])))
        child += chunk(OGF_TEXTURE, sz(tex) + sz(shd))
        child += chunk(OGF_VERTICES, verts) + chunk(OGF_INDICES, ib)
        kids += chunk(ci, child)
        allP.append(P)
    allP = np.concatenate(allP + ([] if bound is None else [bound]))
    c, h = (box_lo + box_hi) / 2, (box_hi - box_lo) / 2
    box = struct.pack("<9f3f3f", 1, 0, 0, 0, 1, 0, 0, 0, 1, *c, *h)
    bn = struct.pack("<I", 1) + sz("piece") + sz("") + box
    ik = struct.pack("<I", 1) + sz("default_object")
    ik += struct.pack("<HH", 1, 0) + box + b"\0" * 16 + b"\0" * 32
    ik += struct.pack("<I", 0) + struct.pack("<12f", *([0, 0, 1, 1] * 3))
    ik += struct.pack("<2fI3f", 1, 1, 0, 0, 0, 0)
    ik += struct.pack("<3f3f", 0, 0, 0, 0, 0, 0)
    ik += struct.pack("<f3f", mass, *c)
    ogf = chunk(OGF_HEADER, header(MT_SKELETON_RIGID, allP))
    ogf += chunk(OGF_CHILDREN, kids)
    ogf += chunk(OGF_S_BONE_NAMES, bn)
    ogf += chunk(OGF_S_IKDATA, ik)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(ogf)


CHIP_SIZES = {"s": 0.025, "m": 0.06, "l": 0.16, "x": 0.3}  # radius, portal_mod_destruct.cpp CHIP_R
CHIP_VARIANTS = 4


def icosahedron():
    t = (1 + 5 ** 0.5) / 2
    v = np.array([[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t],
                  [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]], np.float64)
    f = np.array([[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2],
                  [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5],
                  [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]])
    return v / np.linalg.norm(v, axis=1, keepdims=True), f


def write_chips():
    """Fragment models: squashed, jagged icosahedra, flat-shaded, in each material's texture, 4 sizes x 4 shapes."""
    v0, f = icosahedron()
    rng = np.random.default_rng(11)
    out = GEN / "meshes" / "portal_mod" / "destruct" / "chips"
    n = 0
    for mname, m in MATERIALS.items():
        for sk, r in CHIP_SIZES.items():
            for k in range(CHIP_VARIANTS):
                # a flake: one axis short, one long, every corner pushed in or out
                ax = np.array([1.0, rng.uniform(0.35, 0.6), rng.uniform(0.6, 0.95)])
                if mname == "wood":
                    ax = np.array([1.6, 0.25, 0.4])  # splinters
                v = v0 * rng.uniform(0.7, 1.15, (len(v0), 1)) * ax
                q, _ = np.linalg.qr(rng.normal(size=(3, 3)))
                v = v @ q.T
                v *= r / np.abs(v).max()
                P = v[f].reshape(-1, 3)
                nrm = np.cross(P[1::3] - P[0::3], P[2::3] - P[0::3])
                nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
                N = np.repeat(nrm, 3, 0)
                # planar uv per face along its dominant axis, a bit of the texture per chip
                dom = np.abs(nrm).argmax(1).repeat(3)
                a1 = (dom + 1) % 3
                a2 = (dom + 2) % 3
                uv = np.stack([P[np.arange(len(P)), a1], P[np.arange(len(P)), a2]], 1) / 0.8 + rng.uniform(0, 1, 2)
                idx = np.arange(len(P)).reshape(-1, 3)
                children = {m["tex"]: ([P], [N], [uv], [idx])}
                mass = 4 / 3 * math.pi * r ** 3 * 0.4 * m["density"]
                write_piece_ogf(out / f"{mname}_{sk}{k}.ogf", children, P.min(0), P.max(0), mass)
                n += 1
    print(f"chips: {n} models in {out}")


DENT_VARIANTS = 6  # 0-3 a round's, 4-5 a blast's (portal_mod_destruct.cpp DENT_VARS)
DENT_RIM = 1.32  # the bowl's rim, x the dent's radius: past its ragged edge (1 +- 0.30, the shaders' pm_dent_clip)
DENT_DEPTH = 0.45  # its depth, x the radius (the engine scales the model's z by depth / 0.45: deeper or shallower)


def write_dents():
    """E56 dents: the bowl behind a face cut away round a hit - a polar grid out to DENT_RIM (the unit: the dent's
    radius), DENT_DEPTH deep at the middle, steep at the edge, jagged, flat-shaded; its normals face out of the wall (+z,
    cross(v1 - v0, v2 - v0) as the chips), its rim 0 deep (the engine puts it 5 mm behind the face). A blast's: rougher."""
    rng = np.random.default_rng(23)
    out = GEN / "meshes" / "portal_mod" / "destruct" / "dents"
    n = 0
    NA, NR = 22, 7
    for mname, m in MATERIALS.items():
        for k in range(DENT_VARIANTS):
            blast = k >= 4
            rough = 0.38 if blast else 0.22
            # rings from the middle out: denser at the rim, where the face's edge is
            rho = DENT_RIM * (1 - (1 - np.linspace(0, 1, NR + 1)) ** 1.6)
            P = [np.array([0.0, 0.0, -DENT_DEPTH * rng.uniform(0.85, 1.1)])]
            ring_idx = [[0]]
            phase = rng.uniform(0, 2 * np.pi, 3)
            for ri in range(1, NR + 1):
                a = np.arange(NA) * 2 * np.pi / NA + (ri % 2) * np.pi / NA
                rr = rho[ri] * (1 + (rng.uniform(-0.08, 0.08, NA) if ri < NR else 0))
                prof = np.clip(1 - (rr / DENT_RIM) ** 2, 0, 1) ** 0.5
                lump = 1 + rough * (0.6 * np.sin(3 * a + phase[0]) + 0.4 * np.sin(7 * a + phase[1])) * (rr / DENT_RIM)
                z = -DENT_DEPTH * prof * np.clip(lump * rng.uniform(1 - rough, 1 + rough * 0.5, NA), 0.15, 1.6)
                if ri == NR:
                    z[:] = 0.0
                ring_idx.append(list(range(len(P), len(P) + NA)))
                P.extend(np.stack([rr * np.cos(a), rr * np.sin(a), z], 1))
            P = np.array(P)
            tris = []
            for j in range(NA):  # the middle fan
                tris.append((0, ring_idx[1][j], ring_idx[1][(j + 1) % NA]))
            for ri in range(1, NR):
                A, B = ring_idx[ri], ring_idx[ri + 1]
                # ring ri is turned half a step on when ri is odd: its vertex j sits between ri+1's j and j+1 then,
                # between ri+1's j-1 and j when ri is even
                for j in range(NA):
                    a0, a1 = A[j], A[(j + 1) % NA]
                    if ri % 2 == 1:
                        b0, b1, b2 = B[j], B[(j + 1) % NA], B[(j + 2) % NA]
                    else:
                        b0, b1, b2 = B[(j - 1) % NA], B[j], B[(j + 1) % NA]
                    tris.append((a0, b1, a1))
                    tris.append((a0, b0, b1))
                    del b2
            T = np.array(tris)
            V = P[T]
            nrm = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])
            flip = nrm[:, 2] < 0  # out of the wall
            T[flip] = T[flip][:, ::-1]
            V = P[T]
            nrm = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])
            nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
            Pf = V.reshape(-1, 3)
            N = np.repeat(nrm, 3, 0)
            uvs = 0.5 if blast else 0.2
            uv = Pf[:, :2] * uvs + rng.uniform(0, 1, 2)
            idx = np.arange(len(Pf)).reshape(-1, 3)
            children = {m["tex"]: ([Pf], [N], [uv], [idx])}
            bound = np.array([[0.0, 0.0, 1.0]])  # the light traced 0.28 of the radius out of the wall, not inside it
            write_piece_ogf(out / f"{mname}_{k}.ogf", children, Pf.min(0), Pf.max(0), 1.0, bound=bound)
            n += 1
    n += write_earth_dents(out)
    print(f"dents: {n} models in {out}")


EARTH_RIM = 1.05  # E60: where a crater's bowl meets the ground, x its radius (portal_mod_craters.cpp rim_k)


def write_earth_dents(out):
    """E60: fresh earth - a crater's or a pit's bowl, as the engine digs its collision (portal_mod_craters.cpp): DENT_DEPTH
    (1 - (rho / EARTH_RIM)^2) deep inside EARTH_RIM, then flat out to DENT_RIM (under the ground's ragged cut), a little
    lumpy (clods). Its own generator, so the materials' bowls stay as they were."""
    rng = np.random.default_rng(61)
    NA, NR = 26, 9
    n = 0
    for k in range(DENT_VARIANTS):
        blast = k >= 4
        rough = 0.16 if blast else 0.10
        rho = DENT_RIM * (1 - (1 - np.linspace(0, 1, NR + 1)) ** 1.4)
        P = [np.array([0.0, 0.0, -DENT_DEPTH * rng.uniform(0.95, 1.05)])]
        ring_idx = [[0]]
        phase = rng.uniform(0, 2 * np.pi, 3)
        for ri in range(1, NR + 1):
            a = np.arange(NA) * 2 * np.pi / NA + (ri % 2) * np.pi / NA
            rr = rho[ri] * (1 + (rng.uniform(-0.05, 0.05, NA) if ri < NR else 0))
            prof = np.clip(1 - (rr / EARTH_RIM) ** 2, 0, 1)
            lump = 1 + rough * (0.6 * np.sin(3 * a + phase[0]) + 0.4 * np.sin(5 * a + phase[1]))
            z = -DENT_DEPTH * prof * lump * rng.uniform(1 - rough, 1 + rough, NA)
            z += np.where(rr >= EARTH_RIM, 0.0, rng.uniform(-0.015, 0.015, NA))  # clods in the bowl
            if ri == NR:
                z[:] = 0.0
            ring_idx.append(list(range(len(P), len(P) + NA)))
            P.extend(np.stack([rr * np.cos(a), rr * np.sin(a), z], 1))
        P = np.array(P)
        tris = []
        for j in range(NA):
            tris.append((0, ring_idx[1][j], ring_idx[1][(j + 1) % NA]))
        for ri in range(1, NR):
            A, B = ring_idx[ri], ring_idx[ri + 1]
            for j in range(NA):
                a0, a1 = A[j], A[(j + 1) % NA]
                if ri % 2 == 1:
                    b0, b1 = B[j], B[(j + 1) % NA]
                else:
                    b0, b1 = B[(j - 1) % NA], B[j]
                tris.append((a0, b1, a1))
                tris.append((a0, b0, b1))
        T = np.array(tris)
        V = P[T]
        nrm = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])
        flip = nrm[:, 2] < 0  # up, out of the ground
        T[flip] = T[flip][:, ::-1]
        V = P[T]
        nrm = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
        Pf = V.reshape(-1, 3)
        N = np.repeat(nrm, 3, 0)
        uv = Pf[:, :2] * (0.6 if blast else 0.35) + rng.uniform(0, 1, 2)
        idx = np.arange(len(Pf)).reshape(-1, 3)
        children = {"grnd\\grnd_dirt_dark": ([Pf], [N], [uv], [idx])}
        bound = np.array([[0.0, 0.0, 1.0]])
        write_piece_ogf(out / f"earth_{k}.ogf", children, Pf.min(0), Pf.max(0), 1.0, bound=bound)
        n += 1
    return n


def szs(t):
    return t.encode("cp1251") + b"\0"


def exterior_faces(solid):
    """(axis, sign, i, j, k) of every solid voxel face that borders empty space."""
    out = []
    for a in range(3):
        for sgn in (1, -1):
            nb = np.roll(solid, -sgn, axis=a)
            idx = [slice(None)] * 3
            idx[a] = -1 if sgn == 1 else 0
            nb[tuple(idx)] = False
            f = solid & ~nb
            ijk = np.argwhere(f)
            out.append((a, sgn, ijk))
    return out


def view_png(solid, path, labels=None, yaw_deg=35.0, pitch_deg=30.0, size=1400):
    """Oblique z-buffered splat of the voxels' exterior faces, shaded by face direction (colour per label)."""
    pts, col = [], []
    shade = {(0, 1): 0.75, (0, -1): 0.55, (1, 1): 1.0, (1, -1): 0.35, (2, 1): 0.85, (2, -1): 0.45}
    rng = np.random.default_rng(3)
    pal = rng.integers(70, 256, (int(labels.max()) + 2 if labels is not None else 2, 3)).astype(np.float64)
    for a, sgn, ijk in exterior_faces(solid):
        c = ijk.astype(np.float64) + 0.5
        c[:, a] += 0.5 * sgn
        pts.append(c)
        base = pal[labels[tuple(ijk.T)] + 1] if labels is not None else np.full((len(ijk), 3), 210.0)
        col.append(base * shade[(a, sgn)])
    P = np.concatenate(pts); C = np.concatenate(col)
    cy, sy = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    cp, sp = math.cos(math.radians(pitch_deg)), math.sin(math.radians(pitch_deg))
    x = P[:, 0] * cy - P[:, 2] * sy
    z = P[:, 0] * sy + P[:, 2] * cy
    u = x
    v = P[:, 1] * cp - z * sp
    d = P[:, 1] * sp + z * cp  # towards the viewer = larger
    s = (size - 20) / max(u.max() - u.min(), v.max() - v.min())
    U = ((u - u.min()) * s + 10).astype(np.int64)
    V = ((v.max() - v) * s + 10).astype(np.int64)
    W, H = int(U.max()) + 12, int(V.max()) + 12
    order = np.argsort(d)  # far first, near overwrite
    img = np.zeros((H, W, 3), np.uint8)
    rad = max(1, int(math.ceil(s * 1.05)))
    for du in range(rad):
        for dv in range(rad):
            img[V[order] + dv, U[order] + du] = C[order].astype(np.uint8)
    Image.fromarray(img).save(path)


def quads_png(coll, path, yaw_deg=35.0, pitch_deg=30.0, size=1600):
    """Painter's-algorithm view of the pieces' collision quads, a colour per piece, shaded by facing."""
    rng = np.random.default_rng(5)
    Q, C = [], []
    for p, qs in coll.items():
        col = rng.integers(70, 256, 3)
        for q in qs:
            Q.append(q)
            C.append(col)
    Q = np.array(Q)
    C = np.array(C, np.float64)
    cy, sy = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    cp, sp = math.cos(math.radians(pitch_deg)), math.sin(math.radians(pitch_deg))
    x = Q[..., 0] * cy - Q[..., 2] * sy
    z = Q[..., 0] * sy + Q[..., 2] * cy
    u, v, d = x, Q[..., 1] * cp - z * sp, Q[..., 1] * sp + z * cp
    n = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    light = np.array([0.4, 0.8, 0.3])
    light /= np.linalg.norm(light)
    sh = 0.35 + 0.65 * np.abs(n @ light)
    s = (size - 20) / max(np.ptp(u), np.ptp(v))
    U = (u - u.min()) * s + 10
    Vv = (v.max() - v) * s + 10
    img = Image.new("RGB", (int(U.max()) + 12, int(Vv.max()) + 12), (25, 25, 30))
    dr = ImageDraw.Draw(img)
    for k in np.argsort(d.mean(1)):
        c = tuple(int(x_) for x_ in C[k] * sh[k])
        dr.polygon([(U[k, j], Vv[k, j]) for j in range(4)], fill=c)
    img.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("structure", nargs="?", default="l06_stroyka")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--stage", type=int, default=99)
    ap.add_argument("--chips", action="store_true", help="only the fragment models (and the dents' bowls)")
    args = ap.parse_args()
    write_chips()
    write_dents()  # E56
    if args.chips:
        return
    st = STRUCTURES[args.structure]
    lv, gm, gmx, cform, mtls = load(st)
    T, UV, TX, tri_ib, tri_fib = select_render(lv, gm, gmx, st)
    near_only = set(t.lower() for t in st.get("near_only", ()))
    if near_only:
        skipset = set(t.lower() for t in st.get("solid_skip", ()))
        core = np.array([t not in near_only and t not in skipset for t in TX])
        frc = Frame(building_yaw(T[core]), (0.0, 0.0, 0.0))
        Lc = frc.to_local(T.reshape(-1, 3)).reshape(-1, 3, 3)
        lo, hi = Lc[core].reshape(-1, 3).min(0) - 0.5, Lc[core].reshape(-1, 3).max(0) + 0.5
        sel = ~np.isin(TX, list(near_only)) | ((Lc.mean(1) >= lo) & (Lc.mean(1) <= hi)).all(1)
        print(f"near_only: {int((~sel).sum())} triangles off the building's extent left out")
        T, UV, TX = T[sel], UV[sel], TX[sel]
        tri_ib = [tri_ib[i] for i in np.nonzero(sel)[0]]
        tri_fib = [tri_fib[i] for i in np.nonzero(sel)[0]]
    print(f"render tris {len(T)}, with a fast copy {sum(1 for f in tri_fib if f[0] >= 0)}")
    a_structure = args.structure
    fr, dims, solid, L, keep, X = voxelize(st, T, TX)
    print(f"yaw {math.degrees(fr.yaw):.2f} deg, grid {dims}, solid voxels {int(solid.sum())} ({solid.sum() * R ** 3:.1f} m3)")
    out = ROOT / "_gen"
    if args.stage <= 1:
        for y in (5, 20, 40, 60, 90, 130):
            slice_png(solid, out / f"destruct_slice_y{y:03d}.png", axis=1, at=y)
        slice_png(solid, out / "destruct_slice_x.png", axis=0)
        slice_png(solid, out / "destruct_slice_z.png", axis=2)
        view_png(solid, out / "destruct_view_a.png")
        view_png(solid, out / "destruct_view_b.png", yaw_deg=215.0)
        np.savez_compressed(out / "_cache" / "destruct_stage1.npz", solid=solid, yaw=fr.yaw, origin=fr.origin)
        return
    mat = voxel_materials(solid, X, TX)
    print("material voxels", [int((mat[solid] == k).sum()) for k in range(3)])
    lab = cut_pieces(solid, mat)
    cnt = np.bincount(lab[lab >= 0])
    print(f"pieces {len(cnt)}, voxels min {cnt.min()} median {int(np.median(cnt))} max {cnt.max()}")
    if args.stage <= 2:
        view_png(solid, out / "destruct_pieces_a.png", labels=lab)
        view_png(solid, out / "destruct_pieces_b.png", labels=lab, yaw_deg=215.0)
        view_png(solid, out / "destruct_mat_a.png", labels=mat.astype(np.int64))
        return
    # ------------------------------------------------------------------ stage 3: meshes, boxes, bonds, what to cut
    npc = int(lab.max()) + 1
    skip = ~keep
    riding, free = [], []
    if skip.any():
        dl = lab.copy()
        for _ in range(4):
            for ax in range(3):
                for sh in (1, -1):
                    src = np.roll(dl, sh, axis=ax)
                    put = (dl < 0) & (src >= 0)
                    dl[put] = src[put]

        def touching(ti):
            c = np.floor(L[ti].mean(0)).astype(np.int64)
            return int(dl[tuple(c)]) if ((c >= 0) & (c < np.array(dims))).all() else -1

        free_tex = set(t.lower() for t in st.get("free_pieces", ()))
        # a cluster rides when any of it touches a piece (it was per triangle: half a box on a wall stayed in the air):
        # a small one whole with the piece most of it touches, a long one (an iron beam) each triangle with its own
        for cl in tri_clusters(T, np.nonzero(skip)[0]):
            own = [touching(ti) for ti in cl]
            hit = [o for o in own if o >= 0]
            if hit:
                major = Counter(hit).most_common(1)[0][0]
                P = T[cl].reshape(-1, 3)
                small = (P.max(0) - P.min(0)).max() < 1.5
                riding += [(major if small or o < 0 else o, int(ti)) for o, ti in zip(own, cl)]
            elif all(TX[ti].lower() in free_tex for ti in cl):
                free.append(cl)
    thin = thin_pieces(fr, T, UV, TX, free, lab, st["box"])
    cut_tri = keep.copy()
    for _, ti in riding:
        cut_tri[ti] = True
    for tp in thin:
        cut_tri[tp["idx"]] = True
    print(f"riding tris {len(riding)} of {int(skip.sum())}, pieces of their own {len(thin)} "
          f"({sum(len(tp['idx']) for tp in thin)} tris); render tris cut {int(cut_tri.sum())}")
    pivot_local, cnt, piece_mat, render, coll = build_meshes(fr, lab, mat, X, T, UV, TX, dims, riding)
    V, I, M = cform
    cut_c = cform_cut(fr, cform, solid, mtls, st["box"])
    cut_render = np.concatenate([T[cut_tri]] + [np.zeros((0, 3, 3))])
    kept_render = np.concatenate([render_in_box(lv, gm, st["box"], st["textures"]), T[~cut_tri]])
    extra_c = cform_cut_surface(fr, cform, dims, cut_render, kept_render, st["box"], cut_c)
    print(f"cform: {len(extra_c)} more left on the cut surfaces, {sum(0.5 * np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) for t in V[I[extra_c]].astype(np.float64)):.0f} m2")
    cut_c = np.concatenate([cut_c, extra_c.astype(cut_c.dtype)])
    print(f"cform tris cut {len(cut_c)} of {len(I)}: " +
          ", ".join(f"{mtls[k]} {v}" for k, v in zip(*np.unique(M[cut_c], return_counts=True))))
    box = st["box"]
    keep_c = np.ones(len(I), bool)
    keep_c[cut_c] = False
    region = inside_box(V[I].astype(np.float64), (box[0] - 2, box[1] - 4, box[2] - 2, box[3] + 2, box[4], box[5] + 2))
    gs, low = ground_surfaces(fr, cform, np.nonzero(region & keep_c)[0], dims, mtls)
    # ground anchors: bottom faces of pieces on the ground (up to 0.3 m over its lowest surface, or buried in it up to
    # 1.5 m) or sitting on another of the level's surfaces (one within 0.3 m under the face)
    anchor = np.zeros(npc)
    for a, sgn, ijk, own, nbl in piece_faces(lab):
        if a != 1 or sgn != -1:
            continue
        e = nbl < 0
        x, y, z = ijk[e, 0], ijk[e, 1], ijk[e, 2]
        g = low[x, z]
        d = y - g
        on = (d <= 3) & (d >= -15) & (g * R + fr.origin[1] < box[1] + 2.5)  # the ground is low: where the building's
        # own floor was cut, a column's lowest surface left can be a beam's metal 4 m up
        for k in range(4):
            r = y - k + GROUND_PAD
            ok = (r >= 0) & (r < gs.shape[1])
            on[ok] |= gs[x[ok], r[ok], z[ok]]
        np.add.at(anchor, own[e][on], R * R)
    print(f"anchored pieces {int((anchor > 0).sum())}, anchor area {anchor.sum():.1f} m2")
    bonds = bonds_of(lab)
    print(f"bonds {len(bonds)}")
    # ------------------------------------------------------------------ stage 4: write
    name = a_structure
    vis_dir = GEN / "meshes" / "portal_mod" / "destruct" / name
    ijk_all = np.argwhere(lab >= 0)
    labs = lab[tuple(ijk_all.T)]
    order = np.argsort(labs, kind="stable")
    starts = np.searchsorted(labs[order], np.arange(npc + 1))
    mat_names = list(MATERIALS)
    coll_v, coll_t = [], []
    pieces = []
    nverts_total = 0
    for p in range(npc):
        vox = ijk_all[order[starts[p]:starts[p + 1]]]
        vol = len(vox) * R ** 3
        mname = mat_names[int(piece_mat[p])]
        mass = vol * MATERIALS[mname]["density"]
        bx = piece_boxes(vox, lab, p)
        boxes = [((lo + hi) * 0.5 * R - pivot_local[p], (hi - lo) * 0.5 * R) for lo, hi in bx]
        P_all = np.concatenate([np.concatenate(ch[0]) for ch in render[p].values()])
        blo, bhi = P_all.min(0), P_all.max(0)
        write_piece_ogf(vis_dir / f"p{p:04d}.ogf", render[p], blo, bhi, mass)
        nverts_total += len(P_all)
        q = np.array(coll[p])  # (n, 4, 3) world
        t0 = sum(len(x) for x in coll_t)
        vb = len(coll_v) * 4
        coll_v.append(q.reshape(-1, 3))
        base = nverts_total_c = sum(len(x) for x in coll_v[:-1])
        tri = np.concatenate([np.stack([np.arange(len(q)) * 4, np.arange(len(q)) * 4 + 1, np.arange(len(q)) * 4 + 2], 1),
                              np.stack([np.arange(len(q)) * 4, np.arange(len(q)) * 4 + 2, np.arange(len(q)) * 4 + 3], 1)]) + base
        coll_t.append(tri)
        wv = q.reshape(-1, 3)
        pieces.append(dict(vis=f"portal_mod\\destruct\\{name}\\p{p:04d}", mat=int(piece_mat[p]), mass=mass, vol=vol,
                           pivot=fr.to_world(pivot_local[p]), lo=wv.min(0), hi=wv.max(0), boxes=boxes,
                           tri0=t0, ntri=len(tri), anchor=float(anchor[p])))
    # the planks and iron of their own (after the building's pieces: ids npc..)
    for k, tp in enumerate(thin):
        p = npc + k
        P_all = np.concatenate([np.concatenate(ch[0]) for ch in tp["children"].values()])
        write_piece_ogf(vis_dir / f"p{p:04d}.ogf", tp["children"], P_all.min(0), P_all.max(0), tp["mass"])
        nverts_total += len(P_all)
        q = fr.to_world(box_quads(tp["lo"], tp["hi"]).reshape(-1, 3)).reshape(-1, 4, 3)
        t0 = sum(len(x) for x in coll_t)
        base = sum(len(x) for x in coll_v)
        coll_v.append(q.reshape(-1, 3))
        k4 = np.arange(len(q)) * 4
        tri = np.concatenate([np.stack([k4, k4 + 1, k4 + 2], 1), np.stack([k4, k4 + 2, k4 + 3], 1)]) + base
        coll_t.append(tri)
        wv = q.reshape(-1, 3)
        pieces.append(dict(vis=f"portal_mod\\destruct\\{name}\\p{p:04d}", mat=mat_names.index("wood") if tp["kind"] == "wood" else 0,
                           mass=tp["mass"], vol=tp["vol"], pivot=fr.to_world(tp["pivot"]), lo=wv.min(0), hi=wv.max(0),
                           boxes=[((tp["lo"] + tp["hi"]) * 0.5 - tp["pivot"], (tp["hi"] - tp["lo"]) * 0.5)],
                           tri0=t0, ntri=len(tri), anchor=tp["anchor"]))
        for pc, (nv, nh, ps) in tp["contact"].items():
            n = nv + nh
            s = min(1.0, 30.0 / n)  # contact by samples, at most 0.3 m2: a plank nailed on, not a slab
            nv2 = int(round(nv * s))
            nh2 = max(int(round(nh * s)), 0 if nv2 else 1)
            bonds[(pc, p)] = [nv2, nh2, ps / n * (nv2 + nh2)]
        for b, pt in tp.get("touch", []):
            bonds[(p, npc + b)] = [0, 4, pt * 4]
    print(f"pieces of their own: {len(thin)}, anchored {sum(1 for tp in thin if tp['anchor'] > 0)}, bonded "
          f"{sum(1 for tp in thin if tp['contact'] or tp.get('touch'))}")
    npc += len(thin)
    CV = np.concatenate(coll_v)
    CT = np.concatenate(coll_t)
    print(f"piece render verts {nverts_total}, collision tris {len(CT)}")
    # render cuts from the per-triangle offsets
    cuts = defaultdict(list)
    for ti in np.nonzero(cut_tri)[0]:
        ib, off = tri_ib[ti]
        cuts[(0, ib)].append(off)
        fib, foff = tri_fib[ti]
        if fib >= 0:
            cuts[(1, fib)].append(foff)
    out_pmd = GEN / "levels" / st["level"] / "level.pmd"
    out_pmd.parent.mkdir(parents=True, exist_ok=True)
    b = bytearray(b"PMD1")
    b += struct.pack("<I", 1) + szs(st["level"]) + szs(name)
    b += struct.pack("<II", len(V), len(I))
    b += struct.pack("<f3ff", fr.yaw, *fr.origin, R)
    b += struct.pack("<I", len(cut_c)) + np.asarray(cut_c, "<u4").tobytes()
    b += struct.pack("<I", len(cuts))
    for (fast, ib), offs in sorted(cuts.items()):
        offs = sorted(set(offs))
        b += struct.pack("<BII", fast, ib, len(offs)) + np.asarray(offs, "<u4").tobytes()
    b += struct.pack("<I", len(mat_names))
    for m in mat_names:
        b += szs(MATERIALS[m]["mtl"])
    b += struct.pack("<I", len(pieces))
    for pc in pieces:
        b += szs(pc["vis"])
        b += struct.pack("<BBHff", pc["mat"], 1 if pc["anchor"] > 0 else 0, 0, pc["mass"], pc["vol"])
        b += struct.pack("<3f3f3f", *pc["pivot"], *pc["lo"], *pc["hi"])
        b += struct.pack("<H", len(pc["boxes"]))
        for c, h in pc["boxes"]:
            b += struct.pack("<3f3f", *c, *h)
        b += struct.pack("<IIf", pc["tri0"], pc["ntri"], pc["anchor"])
    b += struct.pack("<I", len(bonds))
    for (pa, pb), (nv, nh, ps) in sorted(bonds.items()):
        n = nv + nh
        pt = fr.to_world(ps / n * R)
        b += struct.pack("<HHBBHff3f", pa, pb, 0 if nv >= nh else 1, 0, 0, n * R * R, nv * R * R, *pt)
    b += struct.pack("<I", len(CV)) + CV.astype("<f4").tobytes()
    b += struct.pack("<I", len(CT)) + CT.astype("<u4").tobytes()
    out_pmd.write_bytes(bytes(b))
    print(f"wrote {out_pmd} ({len(b) / 1e6:.1f} MB), {npc} models in {vis_dir}")
    if args.preview:
        quads_png(coll, out / "destruct_quads_a.png")
        quads_png(coll, out / "destruct_quads_b.png", yaw_deg=215.0)


if __name__ == "__main__":
    main()

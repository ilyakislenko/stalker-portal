r"""Cut the poles, fences, lamps and wires out of every level as objects of their own (engine E59, portal_mod_statics).

  python -I tools/statics_build.py [level ...] [--stats] [--preview N]     (numpy, Pillow)

Reads each level's baked files from the user's own archives (tools/destruct_level.py) and finds, by texture:
  - poles (wooden power poles, concrete masts and posts, metal lamp posts): slender upright pieces of a pole texture; the
    ones that touch make one pole (a pole and its strut); what is bolted on high (crossarms, insulators, platforms) rides
    on it; what stands round its foot (a concrete stub, a lamp post's base) stays and the pole breaks just over it. It is
    cut there into a stump (it stays) and a top (it falls), each closed by a cap of its cross-section;
  - fences (wooden planks and rails, concrete slabs, mesh panels): every piece of a fence texture is one, a long run cut
    every 4.6 m;
  - lamps (bulbs, floodlights, hanging lamps): the touching pieces of lamp textures; one on a pole rides on it when it falls;
  - wires: a wire touching a pole's top goes with it (hidden) when it comes down;
  - panes of glass (E61; any glas\* texture): every piece is one, a big one cut into cells about 1.6 m; it has no model -
    it shatters (drawn and collision out, a burst of glass).
For each: its models (its own triangles, textures and UVs, in its own frame; the same shape twice is one model), its boxes
for the physics, its mass, the level collision triangles that are its own, the render triangles to cut out of the level's
index buffers (normal and fast geometry, every LOD of a progressive mesh).

Out: _gen/gamedata/levels/<level>/level.pms, _gen/gamedata/meshes/portal_mod/statics/<level>/m####.ogf,
     _gen/statics_<level>_*.png (--preview).
"""
import argparse
import hashlib
import math
import struct
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from destruct_level import (FSL_VISUALS, OGF_FASTPATH, OGF_GCONTAINER, Geom, Level, chunks, find,  # noqa: E402
                            load_cform, load_gamemtl, unpack)

GEN = ROOT / "_gen" / "gamedata"
OGF_SWIDATA = 6
MT_NORMAL, MT_PROGRESSIVE = 0, 2

LEVELS = ["l01_escape", "l02_garbage", "l03_agroprom", "l03u_agr_underground", "l04_darkvalley", "l04u_labx18", "l05_bar",
          "l06_rostok", "l07_military", "l08_yantar", "l08u_brainlab", "l10_radar", "l10u_bunker", "l11_pripyat",
          "l12_stancia", "l12_stancia_2", "l12u_sarcofag", "l12u_control_monolith"]

# classes and materials (portal_mod_statics.cpp's order)
POLE, PANEL, LAMP, WIRE, PANE = 0, 1, 2, 3, 4  # PANE: E61, a pane of glass (no model, no body: it shatters)
WOOD, CONCRETE, METAL, GLASS = 0, 1, 2, 3
KINDS = [("wood_pole", POLE, WOOD), ("concrete_pole", POLE, CONCRETE), ("metal_pole", POLE, METAL),
         ("wood_fence", PANEL, WOOD), ("concrete_fence", PANEL, CONCRETE), ("mesh_fence", PANEL, METAL),
         ("lamp", LAMP, GLASS), ("wire", WIRE, METAL), ("glass", PANE, GLASS)]
KIND = {k[0]: i for i, k in enumerate(KINDS)}
TEX_KIND = {
    "wood\\wood_stolb_iov": "wood_pole",
    "ston\\ston_stolb_rail": "concrete_pole", "ston\\ston_stolb": "concrete_pole",
    "prop\\prop_lamppost1": "metal_pole",
    "wood\\wood_zabor_iov": "wood_fence",
    "ston\\ston_zabor_02": "concrete_fence", "ston\\ston_zabor_iov": "concrete_fence",
    "mtl\\mtl_fence2": "mesh_fence", "mtl\\mtl_fence2n": "mesh_fence", "mtl\\mtl_fence3": "mesh_fence",
    "mtl\\mtl_fence5": "mesh_fence", "prop\\prop_zabor_iov": "mesh_fence",
    "prop\\prop_lampa_g": "lamp", "prop\\prop_lampa_g_red2": "lamp", "prop\\prop_lampa_o": "lamp",
    "prop\\prop_lampa_galogen": "lamp", "prop\\prop_prozektor": "lamp", "mtl\\mtl_lampa_pod_01": "lamp",
    "prop\\prop_lamppost1b": "lamp",
    "prop\\prop_provod_01": "wire", "prop\\prop_provod_02": "wire", "prop\\prop_provod_03": "wire",
    "prop\\prop_provod_05": "wire", "wood\\wood_wire": "wire", "crete\\crete_provoda_ql": "wire",
}
DENSITY = {WOOD: 650.0, CONCRETE: 2400.0, METAL: 7800.0, GLASS: 2500.0}
GLASS_CELL = 1.6  # m: E61, a pane bigger than this (a shop window, a skylight) is cut into cells about this big


def tex_kind(tex):
    """The kind of an object a level texture makes (None: the level's own). E61: any glas\\* texture is a pane of glass."""
    k = TEX_KIND.get(tex)
    if k is None and tex.startswith("glas\\"):
        k = "glass"
    return k
# the level's shaders -> the models' (shaders.xr has models\model, model_aref, selflight, transparent ...)
GROUND_MTL = ("earth", "grass", "asphalt", "gravel", "dirt", "sand", "water", "bush", "tree", "mud", "swamp")
PANEL_LEN = 4.6  # m: a fence run longer than this is cut into pieces about this long
TOUCH = 0.03  # m: pieces this close touch


def model_shader(level_shader):
    s = level_shader.split("/", 1)[0].lower() if "/" in level_shader else "default"
    if "aref" in s or "trans" in s:
        return "models\\model_aref"
    if "selflight" in s:
        return "models\\selflight"
    return "models\\model"


# ---------------------------------------------------------------------------------------------------------------- geometry
def normals_of(gm, vb):
    """Per-vertex normals of a level VB (D3DCOLOR, usage NORMAL: bytes b, g, r = z, y, x), or None."""
    for off, typ, usage, uidx in gm.decl[vb]:
        if usage == 3 and typ == 4:
            c = gm.vb[vb][:, off:off + 4].astype(np.float64)
            n = np.stack([c[:, 2], c[:, 1], c[:, 0]], 1) / 255.0 * 2.0 - 1.0
            return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    return None


def visual_extra(lv):
    """Per visual: (its SWI windows or None, its fast path's SWI windows or None); a window (index offset, triangles)."""
    b = lv.b
    co, sz = find(b, 0, len(b), FSL_VISUALS)
    out = []
    for _, vo, vsz in chunks(b, co, co + sz):
        def swi(o, end):
            s = find(b, o, end, OGF_SWIDATA)
            if not s:
                return None
            n = struct.unpack_from("<I", b, s[0] + 16)[0]
            return [struct.unpack_from("<IHH", b, s[0] + 20 + 8 * k)[:2] for k in range(n)]
        f = find(b, vo, vo + vsz, OGF_FASTPATH)
        out.append((swi(vo, vo + vsz), swi(f[0], f[0] + f[1]) if f else None))
    return out


def tri_key(t):
    return tuple(sorted(tuple(np.round(q / 0.002).astype(np.int64).tolist()) for q in t))


class Vis:
    """One static visual's full-detail triangles: world positions, UVs, normals, relative indices, each one's first index
    offset in its IB, and its fast copy's (IB, offset) or (-1, -1)."""

    def __init__(self, L, i):
        lv, gm, gmx = L.lv, L.gm, L.gmx
        v = lv.visuals[i]
        nsw, fsw = L.extra[i]
        vb, vbase, vcnt, ib, ibase, icnt = v["g"]
        self.i, self.ib, self.ibase = i, ib, ibase
        self.tex = lv.texture(i).lower()
        self.shader = model_shader(lv.shaders[v["shader"]])
        self.prog = v["type"] == MT_PROGRESSIVE and bool(nsw)
        allidx = gm.ib[ib][ibase:ibase + icnt].astype(np.int64)
        self.allidx = allidx
        self.windows = nsw if self.prog else None
        if self.prog:
            o, n = nsw[0]
            idx, offs = allidx[o:o + 3 * n], ibase + o + 3 * np.arange(n)
        else:
            idx, offs = allidx[:icnt - icnt % 3], ibase + 3 * np.arange(icnt // 3)
        self.idx = idx.reshape(-1, 3)
        self.offs = offs
        P = gm.positions(vb)[vbase:vbase + vcnt].astype(np.float64)
        U = gm.uv0(vb)
        U = U[vbase:vbase + vcnt] if U is not None else np.zeros((vcnt, 2))
        N = normals_of(gm, vb)
        N = N[vbase:vbase + vcnt] if N is not None else None
        self.T = P[self.idx]
        self.UV = U[self.idx]
        self.N = N[self.idx] if N is not None else None
        self._L, self._fsw = L, fsw
        self._fib = self._foff = None
        self.fast = None
        lo, hi = self.T.reshape(-1, 3).min(0), self.T.reshape(-1, 3).max(0)
        self.lo, self.hi = lo, hi


    def fast_map(self):
        """(fast IB per triangle, its offset there) - -1 where the fast geometry has no coincident triangle."""
        if self._fib is not None:
            return self._fib, self._foff
        self._fib = np.full(len(self.T), -1, np.int64)
        self._foff = np.full(len(self.T), -1, np.int64)
        v = self._L.lv.visuals[self.i]
        if "fast" in v:
            gmx = self._L.gmx
            fvb, fvbase, fvcnt, fib, fibase, ficnt = v["fast"]
            fall = gmx.ib[fib][fibase:fibase + ficnt].astype(np.int64)
            fsw = self._fsw
            if self.prog and fsw:
                o, n = fsw[0]
                fidx, foffs = fall[o:o + 3 * n], fibase + o + 3 * np.arange(n)
            else:
                fidx, foffs = fall[:ficnt - ficnt % 3], fibase + 3 * np.arange(ficnt // 3)
            FP = gmx.positions(fvb)[fvbase:fvbase + fvcnt].astype(np.float64)
            fidx = fidx.reshape(-1, 3)
            look = {tri_key(t): int(o) for t, o in zip(FP[fidx], foffs)}
            self.fast = dict(ib=fib, ibase=fibase, allidx=fall)
            for k, t in enumerate(self.T):
                hit = look.get(tri_key(t))
                if hit is not None:
                    self._fib[k], self._foff[k] = fib, hit
        return self._fib, self._foff


class LevelData:
    def __init__(self, name):
        self.name = name
        files = [f"levels\\{name}\\level", f"levels\\{name}\\level.geom", f"levels\\{name}\\level.geomx",
                 f"levels\\{name}\\level.cform", "gamemtl.xr"]
        p_level, p_geom, p_geomx, p_cform, p_mtl = unpack(files)
        self.lv = Level(p_level)
        self.gm = Geom(p_geom)
        self.gmx = Geom(p_geomx)
        self.extra = visual_extra(self.lv)
        V, I, M = load_cform(p_cform)
        self.cV, self.cI, self.cM = V.astype(np.float64), I.astype(np.int64), M.astype(np.int64)
        self.mtl = load_gamemtl(p_mtl)
        ct = self.cV[self.cI]
        self.c_lo, self.c_hi = ct.min(1), ct.max(1)
        self.c_order = np.argsort(self.c_lo[:, 0], kind="stable")
        self.c_lo_sorted = self.c_lo[self.c_order, 0]
        self.c_maxw = float((self.c_hi[:, 0] - self.c_lo[:, 0]).max())
        names = [self.mtl.get(int(m), "") for m in range(int(self.cM.max()) + 1)]
        self.c_ground = np.array([any(g in n.lower() for g in GROUND_MTL) for n in names])[self.cM]
        self.vis = {}
        self.vbox = []
        for i, v in enumerate(self.lv.visuals):
            ok = v["type"] in (MT_NORMAL, MT_PROGRESSIVE) and "g" in v
            self.vbox.append(v["bbox"] if ok else (1e9, 1e9, 1e9, -1e9, -1e9, -1e9))
        self.vbox = np.array(self.vbox)

    def get(self, i):
        if i not in self.vis:
            self.vis[i] = Vis(self, i)
        return self.vis[i]

    def visuals_in(self, lo, hi):
        b = self.vbox
        return np.nonzero((b[:, 0] <= hi[0]) & (b[:, 3] >= lo[0]) & (b[:, 1] <= hi[1]) & (b[:, 4] >= lo[1]) &
                          (b[:, 2] <= hi[2]) & (b[:, 5] >= lo[2]))[0]

    def cform_in(self, lo, hi):
        """Indices of the collision triangles wholly inside the box."""
        a = np.searchsorted(self.c_lo_sorted, lo[0], "left")
        b = np.searchsorted(self.c_lo_sorted, hi[0], "right")
        cand = self.c_order[a:b]
        m = ((self.c_lo[cand] >= lo) & (self.c_hi[cand] <= hi)).all(1)
        return cand[m]

    def cform_crossing(self, x, z):
        """Collision triangles whose box holds the vertical line (x, z)."""
        a = np.searchsorted(self.c_lo_sorted, x - self.c_maxw, "left")
        b = np.searchsorted(self.c_lo_sorted, x, "right")
        cand = self.c_order[a:b]
        m = (self.c_hi[cand, 0] >= x) & (self.c_lo[cand, 2] <= z) & (self.c_hi[cand, 2] >= z)
        return cand[m]


def components(T, q=0.01):
    """Connected pieces of triangles T (n, 3, 3) by shared corners (within q): a label per triangle."""
    if len(T) == 0:
        return np.zeros(0, np.int64)
    key = np.round(T.reshape(-1, 3) / q).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.reshape(-1, 3)
    lab = np.arange(inv.max() + 1)
    a, b, c = inv[:, 0], inv[:, 1], inv[:, 2]
    while True:
        m = np.minimum(np.minimum(lab[a], lab[b]), lab[c])
        new = lab.copy()
        np.minimum.at(new, a, m)
        np.minimum.at(new, b, m)
        np.minimum.at(new, c, m)
        new = new[new]
        new = new[new]
        if np.array_equal(new, lab):
            break
        lab = new
    _, comp = np.unique(lab[a], return_inverse=True)
    return comp


def seg_dist(P, A, B):
    ab = B - A
    t = np.clip(((P - A) * ab).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-12), 0.0, 1.0)
    return np.linalg.norm(P - (A + ab * t[..., None]), axis=-1)


def pt_tri_dist(P, T):
    """The least distance from each point of P (m, 3) to the triangles T (n, 3, 3)."""
    out = np.full(len(P), np.inf)
    if len(P) == 0 or len(T) == 0:
        return out
    step = max(1, 400000 // max(len(T), 1))
    for s in range(0, len(P), step):
        p = P[s:s + step, None, :]
        a, b, c = T[None, :, 0], T[None, :, 1], T[None, :, 2]
        n = np.cross(b - a, c - a)
        nn = np.linalg.norm(n, axis=-1)
        nu = n / np.maximum(nn, 1e-12)[..., None]
        d_pl = ((p - a) * nu).sum(-1)
        q = p - nu * d_pl[..., None]
        c0 = (np.cross(b - a, q - a) * n).sum(-1)
        c1 = (np.cross(c - b, q - b) * n).sum(-1)
        c2 = (np.cross(a - c, q - c) * n).sum(-1)
        inside = (c0 >= 0) & (c1 >= 0) & (c2 >= 0) & (nn > 1e-10)
        de = np.minimum(np.minimum(seg_dist(p, a, b), seg_dist(p, b, c)), seg_dist(p, c, a))
        d = np.where(inside, np.abs(d_pl), de)
        out[s:s + step] = d.min(1)
    return out


def hull2(P):
    """Convex hull (counter-clockwise in x, z) of 2D points."""
    P = sorted(set(map(tuple, np.round(P, 5).tolist())))
    if len(P) < 3:
        return np.array(P)

    def cr(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return np.array(lo[:-1] + up[:-1])


def poly_area(H):
    if len(H) < 3:
        return 0.0
    x, y = H[:, 0], H[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def section(T, h):
    """The points where the triangles T cross the plane y = h (x, z)."""
    pts = []
    for t in T:
        s = t[:, 1] - h
        for k in range(3):
            j = (k + 1) % 3
            if (s[k] < 0) != (s[j] < 0):
                f = s[k] / (s[k] - s[j])
                p = t[k] + (t[j] - t[k]) * f
                pts.append((p[0], p[2]))
    return np.array(pts) if pts else np.zeros((0, 2))


def clip(T, UV, N, h, above):
    """The part of each triangle above (or below) the plane y = h: triangles, UVs, normals."""
    ot, ou, on = [], [], []
    sg = 1.0 if above else -1.0
    for t, u, n in zip(T, UV, N):
        s = (t[:, 1] - h) * sg
        if (s >= 0).all():
            ot.append(t), ou.append(u), on.append(n)
            continue
        if (s < 0).all():
            continue
        pp, pu, pn = [], [], []
        for k in range(3):
            j = (k + 1) % 3
            if s[k] >= 0:
                pp.append(t[k]), pu.append(u[k]), pn.append(n[k])
            if (s[k] >= 0) != (s[j] >= 0):
                f = s[k] / (s[k] - s[j])
                pp.append(t[k] + (t[j] - t[k]) * f), pu.append(u[k] + (u[j] - u[k]) * f), pn.append(n[k] + (n[j] - n[k]) * f)
        for k in range(1, len(pp) - 1):
            ot.append(np.array([pp[0], pp[k], pp[k + 1]]))
            ou.append(np.array([pu[0], pu[k], pu[k + 1]]))
            on.append(np.array([pn[0], pn[k], pn[k + 1]]))
    if not ot:
        return np.zeros((0, 3, 3)), np.zeros((0, 3, 2)), np.zeros((0, 3, 3))
    return np.array(ot), np.array(ou), np.array(on)


def obb(P):
    """A box round points: centre, half sizes, axes (rows)."""
    c = P.mean(0)
    if len(P) < 4:
        R = np.eye(3)
    else:
        w, v = np.linalg.eigh(np.cov((P - c).T) + np.eye(3) * 1e-9)
        R = v[:, ::-1].T
        if np.linalg.det(R) < 0:
            R[2] = -R[2]
    L = (P - c) @ R.T
    lo, hi = L.min(0), L.max(0)
    c = c + ((lo + hi) * 0.5) @ R
    return c, np.maximum((hi - lo) * 0.5, 0.02), R


# ---------------------------------------------------------------------------------------------------------------- objects
class Part:
    """Triangles of one visual taken by an object: the visual, which of its triangles."""

    def __init__(self, vis, sel):
        self.vis, self.sel = vis, np.asarray(sel, np.int64)

    @property
    def T(self):
        return self.vis.T[self.sel]


class Obj:
    def __init__(self, kind):
        self.kind = kind
        self.parts = []  # Part
        self.seeds = []  # (Part list of one seed piece) - poles
        self.riders = []  # Part lists - poles
        self.links = []
        self.h_cut = {}  # seed index -> cut height
        self.measure = 0.0
        self.cut_only = []  # Part: drawn by the level until it breaks, then gone (a lamp's glow), not in its model

    def tris(self):
        return np.concatenate([p.T for p in self.parts]) if self.parts else np.zeros((0, 3, 3))


def kind_pieces(L, kinds):
    """Every piece of the given kinds' textures on the level: (kind, [Part, ...], tris)."""
    by_tex = defaultdict(list)
    for i, v in enumerate(L.lv.visuals):
        if v["type"] in (MT_NORMAL, MT_PROGRESSIVE) and "g" in v:
            k = tex_kind(L.lv.texture(i).lower())
            if k in kinds:
                by_tex[k].append(i)
    out = defaultdict(list)
    for k, vis_ids in by_tex.items():
        allT, owner = [], []
        for i in vis_ids:
            vv = L.get(i)
            allT.append(vv.T)
            owner += [(i, j) for j in range(len(vv.T))]
        T = np.concatenate(allT)
        lab = components(T)
        owner = np.array(owner)
        for c in range(lab.max() + 1 if len(lab) else 0):
            sel = np.nonzero(lab == c)[0]
            parts = []
            for i in np.unique(owner[sel, 0]):
                parts.append(Part(L.get(int(i)), owner[sel][owner[sel, 0] == i, 1]))
            out[k].append((parts, T[sel]))
    return out


def slender(T):
    """(is a pole's shaft, its axis length, its bottom point): long, thin and within 35 deg of upright."""
    P = T.reshape(-1, 3)
    c, h, R = obb(P)
    ax = int(np.argmax(h))
    L = 2 * h[ax]
    w = 2 * np.sort(h)[1]
    up = abs(R[ax][1])
    ok = L >= 2.5 and w <= 0.25 * L and w <= 0.9 and up >= math.cos(math.radians(35))
    return ok, L, P[np.argmin(P[:, 1])]


def ground_at(L, x, z, y0, skip):
    """The highest upward-facing collision surface under (x, y0, z) that is not one of `skip`."""
    cand = L.cform_crossing(x, z)
    if len(skip):
        cand = cand[~np.isin(cand, skip)]
    best = -1e9
    for t in L.cV[L.cI[cand]]:
        a, b, c = t
        den = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
        if abs(den) < 1e-12:
            continue
        w0 = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / den
        w1 = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / den
        w2 = 1 - w0 - w1
        if min(w0, w1, w2) < -1e-4:
            continue
        y = w0 * a[1] + w1 * b[1] + w2 * c[1]
        n = np.cross(b - a, c - a)
        if y <= y0 and y > best and abs(n[1]) > 0.3 * np.linalg.norm(n):
            best = y
    return best


def neighbours(L, lo, hi, skip_kinds=True):
    """Pieces (any texture but the terrain and the objects' own kinds) of the visuals in the box, triangles wholly in it."""
    out = []
    for i in L.visuals_in(lo, hi):
        tex = L.lv.texture(int(i)).lower()
        if tex.startswith("terrain\\") or (skip_kinds and tex_kind(tex)):
            continue
        vv = L.get(int(i))
        m = ((vv.T.min(1) >= lo) & (vv.T.max(1) <= hi)).all(1)
        sel = np.nonzero(m)[0]
        if not len(sel):
            continue
        lab = components(vv.T[sel])
        for c in range(lab.max() + 1):
            s = sel[lab == c]
            out.append(Part(vv, s))
    return out


def touches(A, B, tol=TOUCH):
    """Do the triangle sets A and B come within tol of each other (their corners against the other's triangles)?"""
    alo, ahi = A.reshape(-1, 3).min(0) - tol, A.reshape(-1, 3).max(0) + tol
    blo, bhi = B.reshape(-1, 3).min(0), B.reshape(-1, 3).max(0)
    if (alo > bhi).any() or (ahi < blo).any():
        return False
    PA = np.unique(np.round(A.reshape(-1, 3), 4), axis=0)
    PB = np.unique(np.round(B.reshape(-1, 3), 4), axis=0)
    PA = PA[((PA >= blo - tol) & (PA <= bhi + tol)).all(1)]
    PB = PB[((PB >= alo) & (PB <= ahi)).all(1)]
    return (len(PA) and pt_tri_dist(PA, B).min() <= tol) or (len(PB) and pt_tri_dist(PB, A).min() <= tol)


def make_poles(L, pieces):
    """Poles: slender seeds of the pole kinds, merged when they touch; footings raise the cut; riders bolted on above it."""
    seeds, loose = [], []
    for k in ("wood_pole", "concrete_pole", "metal_pole"):
        for parts, T in pieces.get(k, []):
            ok, ln, bottom = slender(T)
            (seeds if ok else loose).append((k, parts, T))
    # touching seeds -> one pole
    n = len(seeds)
    par = list(range(n))

    def f(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    for a in range(n):
        for b in range(a + 1, n):
            if touches(seeds[a][2], seeds[b][2], 0.06):
                par[f(a)] = f(b)
    groups = defaultdict(list)
    for a in range(n):
        groups[f(a)].append(a)
    loose_used = np.zeros(len(loose), bool)
    poles = []
    for g in groups.values():
        o = Obj(KIND[seeds[g[0]][0]])
        for a in g:
            o.seeds.append(seeds[a][1])
        T_all = np.concatenate([seeds[a][2] for a in g])
        lo, hi = T_all.reshape(-1, 3).min(0), T_all.reshape(-1, 3).max(0)
        if (hi - lo)[[0, 2]].max() > 10.0:
            continue
        glo, ghi = lo - [2.0, 0.4, 2.0], hi + [2.0, 2.5, 2.0]  # (a lamppost's arm rises 1.7 m over its post)
        near = neighbours(L, glo, ghi)
        # the loose pieces of the pole textures near it (crossarms, short bits) are candidates too
        for li, (k, parts, T) in enumerate(loose):
            if not loose_used[li]:
                Tl = T.reshape(-1, 3)
                if (Tl.min(0) >= glo).all() and (Tl.max(0) <= ghi).all():
                    for p in parts:
                        p.loose = li
                        near.append(p)
        seedT = [np.concatenate([p.T for p in o.seeds[s]]) for s in range(len(o.seeds))]
        # each seed's ground and cut height
        own_c = L.cform_in(lo - 0.15, hi + 0.15)
        for s, T in enumerate(seedT):
            P = T.reshape(-1, 3)
            bot = P[np.argmin(P[:, 1])]
            low = P[P[:, 1] < bot[1] + 0.5]
            cx, cz = low[:, 0].mean(), low[:, 2].mean()
            g = ground_at(L, cx, cz, bot[1] + 2.0, own_c)
            base = max(bot[1], g if g > -1e8 else bot[1])
            o.h_cut[s] = base + 0.35
        # footings: pieces touching a seed low down, not much taller than a man - the pole breaks just over them
        taken = set()
        for ni, p in enumerate(near):
            T = p.T
            P = T.reshape(-1, 3)
            ext = P.max(0) - P.min(0)
            if ext.max() > 3.5:
                continue
            for s, Ts in enumerate(seedT):
                if P[:, 1].min() < o.h_cut[s] and P[:, 1].max() < o.h_cut[s] - 0.35 + 3.2 and touches(T, Ts):
                    o.h_cut[s] = max(o.h_cut[s], P[:, 1].max() + 0.12)
                    taken.add(ni)
        # riders: touching the pole (or a rider) wholly over its cut
        body = [np.concatenate([Ts[Ts[:, :, 1].max(1) > o.h_cut[s]] for s, Ts in enumerate(seedT)])]
        for _ in range(3):
            added = False
            for ni, p in enumerate(near):
                if ni in taken:
                    continue
                T = p.T
                P = T.reshape(-1, 3)
                ext = P.max(0) - P.min(0)
                if ext.max() > 4.0 or P[:, 1].min() < min(o.h_cut.values()) - 0.05:
                    continue
                if any(touches(T, B) for B in body):
                    if p.vis.tex.startswith("glow\\"):
                        o.cut_only.append(p)  # a lamp's glow on it goes out as it falls
                    else:
                        o.riders.append(p)
                    body.append(T)
                    taken.add(ni)
                    added = True
                    if hasattr(p, "loose"):
                        loose_used[p.loose] = True
            if not added:
                break
        o.parts = [p for s in o.seeds for p in s] + o.riders
        poles.append(o)
    return poles


def split_run(parts, T, max_len=PANEL_LEN):
    """A fence piece longer than max_len along its run: cut into pieces by its triangles' centres."""
    P = T.reshape(-1, 3)
    xz = P[:, [0, 2]]
    c = xz.mean(0)
    w, v = np.linalg.eigh(np.cov((xz - c).T) + np.eye(2) * 1e-9)
    ax = v[:, -1]
    s_all = (T.mean(1)[:, [0, 2]] - c) @ ax
    L = (xz - c) @ ax
    length = L.max() - L.min()
    if length <= max_len * 1.3:
        return [parts]
    nb = int(math.ceil(length / max_len))
    edges = np.linspace(L.min(), L.max(), nb + 1)
    out = []
    # map T rows back to parts
    rows = []
    for pi, p in enumerate(parts):
        rows += [(pi, j) for j in p.sel]
    rows = np.array(rows)
    b = np.clip(np.searchsorted(edges, s_all, "right") - 1, 0, nb - 1)
    for k in range(nb):
        m = np.nonzero(b == k)[0]
        if not len(m):
            continue
        sub = []
        for pi in np.unique(rows[m, 0]):
            sub.append(Part(parts[pi].vis, rows[m][rows[m, 0] == pi, 1]))
        out.append(sub)
    return out


def make_panels(L, pieces):
    out = []
    for k in ("wood_fence", "concrete_fence", "mesh_fence"):
        for parts, T in pieces.get(k, []):
            P = T.reshape(-1, 3)
            ext = P.max(0) - P.min(0)
            if len(T) < 2 or ext.max() < 0.25 or ext[1] < 0.2:
                continue  # a nail, a flat bit lying
            for sub in split_run(parts, T):
                o = Obj(KIND[k])
                o.parts = sub
                out.append(o)
    return out


def split_cells(parts, T, cell=GLASS_CELL):
    """E61: a pane bigger than cell x cell in its own plane: cut into cells by its triangles' centres."""
    P = T.reshape(-1, 3)
    c = P.mean(0)
    w, v = np.linalg.eigh(np.cov((P - c).T) + np.eye(3) * 1e-9)
    ax = v[:, [2, 1]]  # its two long ways
    uv = (P - c) @ ax
    lo, hi = uv.min(0), uv.max(0)
    nb = np.maximum(np.ceil((hi - lo) / cell - 0.3), 1).astype(int)
    if (nb == 1).all():
        return [parts]
    cuv = (T.mean(1) - c) @ ax
    b = np.clip(((cuv - lo) / np.maximum(hi - lo, 1e-6) * nb).astype(int), 0, nb - 1)
    key = b[:, 0] * nb[1] + b[:, 1]
    rows = []
    for pi, pt in enumerate(parts):
        rows += [(pi, j) for j in pt.sel]
    rows = np.array(rows)
    out = []
    for k in np.unique(key):
        m = np.nonzero(key == k)[0]
        sub = []
        for pi in np.unique(rows[m, 0]):
            sub.append(Part(parts[pi].vis, rows[m][rows[m, 0] == pi, 1]))
        out.append(sub)
    return out


def tri_area(T):
    return 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)


def make_glass(L, pieces):
    """E61: the panes of glass: every piece of a glas\\* texture, a big one cut into cells."""
    out = []
    for parts, T in pieces.get("glass", []):
        if len(T) < 1 or tri_area(T).sum() < 0.03:
            continue  # a sliver, a shard drawn on a frame
        for sub in split_cells(parts, T):
            o = Obj(KIND["glass"])
            o.parts = sub
            out.append(o)
    return out


def whole_parts_in(L, lo, hi):
    """Whole connected pieces (by shared corners, over the whole visual) of the visuals in the box that lie wholly in it:
    any texture but the terrain's and the objects' own kinds (a lamp's housing, not a cut-out bit of the wall it hangs on)."""
    out = []
    for i in L.visuals_in(lo, hi):
        tex = L.lv.texture(int(i)).lower()
        if tex.startswith("terrain\\") or tex_kind(tex):
            continue
        vv = L.get(int(i))
        if len(vv.T) > 20000:
            continue
        if not hasattr(vv, "comp"):
            vv.comp = components(vv.T)
        inside = ((vv.T.min(1) >= lo) & (vv.T.max(1) <= hi)).all(1)
        for c in np.unique(vv.comp[inside]):
            sel = np.nonzero(vv.comp == c)[0]
            if inside[sel].all():
                out.append(Part(vv, sel))
    return out


def make_lamps(L, pieces):
    items = pieces.get("lamp", [])
    n = len(items)
    par = list(range(n))

    def f(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    for a in range(n):
        for b in range(a + 1, n):
            if touches(items[a][1], items[b][1], 0.02):
                par[f(a)] = f(b)
    groups = defaultdict(list)
    for a in range(n):
        groups[f(a)].append(a)
    out = []
    housing_taken = set()
    for g in groups.values():
        T = np.concatenate([items[a][1] for a in g])
        ext = T.reshape(-1, 3).max(0) - T.reshape(-1, 3).min(0)
        if ext.max() > 2.5:
            continue
        o = Obj(KIND["lamp"])
        o.parts = [p for a in g for p in items[a][0]]
        # its housing, its shade, its bracket: small whole pieces of other textures touching it
        lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0)
        body = [T]
        near = [p for p in whole_parts_in(L, lo - 0.7, hi + 0.7) if (p.T.reshape(-1, 3).max(0) - p.T.reshape(-1, 3).min(0)).max() <= 1.3]
        for _ in range(2):
            added = False
            for p in near:
                key = (p.vis.i, int(p.sel[0]))
                if key in housing_taken:
                    continue
                if any(touches(p.T, B, 0.03) for B in body):
                    allP = np.concatenate([B.reshape(-1, 3) for B in body] + [p.T.reshape(-1, 3)])
                    if (allP.max(0) - allP.min(0)).max() > 2.5:
                        continue
                    if L.lv.texture(p.vis.i).lower().startswith("glow\\"):
                        o.cut_only.append(p)  # its glow goes out with it
                        housing_taken.add(key)
                        continue
                    o.parts.append(p)
                    body.append(p.T)
                    housing_taken.add(key)
                    added = True
            if not added:
                break
        out.append(o)
    return out


def make_wires(L, pieces, poles):
    """Wires touching a pole's top: an object linked to every such pole."""
    out = []
    tops = []
    for pi, o in enumerate(poles):
        T = o.tris()
        hc = min(o.h_cut.values())
        T = T[T[:, :, 1].max(1) > hc]
        tops.append((T, T.reshape(-1, 3).min(0) - 0.3, T.reshape(-1, 3).max(0) + 0.3))
    for parts, T in pieces.get("wire", []):
        P = T.reshape(-1, 3)
        lo, hi = P.min(0), P.max(0)
        linked = []
        for pi, (Tp, plo, phi) in enumerate(tops):
            if len(Tp) and not ((lo > phi).any() or (hi < plo).any()) and touches(T, Tp, 0.3):
                linked.append(pi)
        if linked:
            o = Obj(KIND["wire"])
            o.parts = parts
            o.wire_poles = linked
            out.append(o)
    return out


# ---------------------------------------------------------------------------------------------------------------- models
def winding_sign(T, N):
    """+1 when (b - a) x (c - a) points along the triangles' normals (outwards), -1 when against."""
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    s = (n * N.mean(1)).sum(1)
    return 1.0 if s.sum() >= 0 else -1.0


def flat_normals(T, sign):
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]) * sign
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    return np.repeat(n[:, None], 3, 1)


def cap_tris(H, h, down, sign):
    """A cap over the hull H (x, z) at y = h facing down (or up), wound like the level's triangles."""
    c = H.mean(0)
    out = []
    for k in range(len(H)):
        a, b = H[k], H[(k + 1) % len(H)]
        t = np.array([[c[0], h, c[1]], [a[0], h, a[1]], [b[0], h, b[1]]])
        n = np.cross(t[1] - t[0], t[2] - t[0]) * sign
        if (n[1] > 0) == down:
            t = t[[0, 2, 1]]
        out.append(t)
    return np.array(out) if out else np.zeros((0, 3, 3))


def frame_of(P, pivot):
    """The object's yaw: its horizontal extent's long direction, in [0, pi)."""
    xz = P[:, [0, 2]] - pivot[[0, 2]]
    if len(xz) < 3:
        return 0.0
    w, v = np.linalg.eigh(np.cov(xz.T) + np.eye(2) * 1e-9)
    ax = v[:, -1]
    yaw = math.atan2(-ax[1], ax[0]) % math.pi  # its local x = (cos, 0, -sin) along the long direction
    return yaw if w[-1] > 1.2 * w[0] else 0.0


def rot_y(yaw):
    """World -> local rows for a frame turned by yaw round y (its x axis along (cos, 0, -sin))."""
    c, s = math.cos(yaw), math.sin(yaw)
    return np.array([[c, 0.0, -s], [0.0, 1.0, 0.0], [s, 0.0, c]])


class Models:
    """The level's models: the same shape (positions, UVs, textures in its own frame) once."""

    def __init__(self, level):
        self.level = level
        self.keys = {}
        self.items = []

    def add(self, children):
        """children: {(tex, shader): (T local, UV, N)} -> model index."""
        h = hashlib.sha1()
        for key in sorted(children):
            T, UV, N = children[key]
            h.update(repr(key).encode())
            rows = np.concatenate([np.round(T.reshape(-1, 3) / 0.001), np.round(UV.reshape(-1, 2) / 0.001)], 1).astype(np.int64)
            tri = rows.reshape(-1, 15)
            tri = tri[np.lexsort(tri.T[::-1])]
            h.update(tri.tobytes())
        k = h.hexdigest()
        if k not in self.keys:
            self.keys[k] = len(self.items)
            self.items.append(children)
        return self.keys[k]

    def vis(self, m):
        return f"portal_mod\\statics\\{self.level}\\m{m:04d}"

    def write(self, mass_of):
        from destruct_build import write_piece_ogf
        out = GEN / "meshes" / "portal_mod" / "statics" / self.level
        out.mkdir(parents=True, exist_ok=True)
        for old in out.glob("m*.ogf"):
            old.unlink()
        for m, ch in enumerate(self.items):
            kids = {}
            allP = []
            for key, (T, UV, N) in ch.items():
                P = T.reshape(-1, 3)
                kids[key] = [[P], [N.reshape(-1, 3)], [UV.reshape(-1, 2)], [np.arange(len(P)).reshape(-1, 3)]]
                allP.append(P)
            allP = np.concatenate(allP)
            write_piece_ogf(out / f"m{m:04d}.ogf", kids, allP.min(0), allP.max(0), mass_of.get(m, 10.0))


def build_model(o, tris_uv_n, pivot, yaw, models):
    """tris_uv_n: list of ((tex, shader), T world, UV, N) -> model index (in the frame pivot / yaw)."""
    Rw = rot_y(yaw)
    ch = defaultdict(lambda: [[], [], []])
    for key, T, UV, N in tris_uv_n:
        if not len(T):
            continue
        ch[key][0].append((T.reshape(-1, 3) - pivot) @ Rw.T)
        ch[key][1].append(UV.reshape(-1, 2))
        ch[key][2].append(N.reshape(-1, 3) @ Rw.T)
    children = {k: (np.concatenate(v[0]).reshape(-1, 3, 3), np.concatenate(v[1]).reshape(-1, 3, 2),
                    np.concatenate(v[2]).reshape(-1, 3, 3)) for k, v in ch.items()}
    if not children:
        return -1
    return models.add(children)


def part_geom(p, sign_hint=None):
    vv = p.vis
    T, UV = vv.T[p.sel], vv.UV[p.sel]
    if vv.N is not None:
        N = vv.N[p.sel]
    else:
        N = flat_normals(T, 1.0)
    return (vv.tex, vv.shader), T, UV, N


# ---------------------------------------------------------------------------------------------------------------- cuts
def render_cuts(o):
    """(fast, ib, offset) of every render triangle of the object: its full-detail ones, their fast copies, and for a
    progressive mesh every LOD's triangles made of its vertices."""
    cuts = set()
    for p in o.parts + o.cut_only:
        vv = p.vis
        fib, foff = vv.fast_map()
        for k in p.sel:
            cuts.add((0, vv.ib, int(vv.offs[k])))
            if fib[k] >= 0:
                cuts.add((1, int(fib[k]), int(foff[k])))
        if vv.prog:
            vset = np.unique(vv.idx[p.sel])
            all3 = vv.allidx[:len(vv.allidx) - len(vv.allidx) % 3].reshape(-1, 3)
            m = np.isin(all3, vset).all(1)
            for t in np.nonzero(m)[0]:
                cuts.add((0, vv.ib, vv.ibase + 3 * int(t)))
            if vv.fast is not None:
                fs = vv.fast
                hit = foff[p.sel] >= 0
                if hit.any():
                    frel = (foff[p.sel][hit] - fs["ibase"]) // 3
                    fall3 = fs["allidx"][:len(fs["allidx"]) - len(fs["allidx"]) % 3].reshape(-1, 3)
                    fset = np.unique(fall3[frel])
                    fm = np.isin(fall3, fset).all(1)
                    for t in np.nonzero(fm)[0]:
                        cuts.add((1, fs["ib"], fs["ibase"] + 3 * int(t)))
    return sorted(cuts)


C_ON = 0.12  # m: a collision triangle's point this close to an object's render triangles is on it
# the collision materials (parts of their names) each class and material may take: not the brick wall boards are nailed
# on, the concrete a lamp hangs on, the ground (a broken one would leave a hole in the wall's collision)
C_ALLOW = {
    (POLE, WOOD): ("wood", "metal", "tin", "default", "concrete"),  # (a footing's concrete stays: under the cut)
    (POLE, CONCRETE): ("concrete", "metal", "tin", "default", "wood"),
    (POLE, METAL): ("metal", "tin", "default", "concrete"),
    (PANEL, WOOD): ("wood", "metal", "tin", "default"),
    (PANEL, CONCRETE): ("concrete", "metal", "setka", "default", "wood"),
    (PANEL, METAL): ("setka", "metal", "tin", "default", "wood"),
    (LAMP, WOOD): ("tin", "metal", "glass", "default"),
    (PANE, GLASS): ("glass",),  # E61: only the glass (not the frame's wood or metal it sits in)
}
C_STEP = 0.25  # m: between the points a collision triangle is sampled at
_GRID = {}


def tri_grid(n):
    """Barycentric weights of a triangle's points on an n-step grid (corners and edges included)."""
    if n not in _GRID:
        w = [(i / n, j / n, 1 - (i + j) / n) for i in range(n + 1) for j in range(n + 1 - i)]
        _GRID[n] = np.array(w)
    return _GRID[n]


def cform_overlap(L, lo, hi):
    """Indices of the collision triangles whose box meets the box."""
    a = np.searchsorted(L.c_lo_sorted, lo[0] - L.c_maxw, "left")
    b = np.searchsorted(L.c_lo_sorted, hi[0], "right")
    cand = L.c_order[a:b]
    m = ((L.c_lo[cand] <= hi) & (L.c_hi[cand] >= lo)).all(1)
    return cand[m]


def best_split(s_lo, s_hi):
    """The value along a line that best parts the points s_lo (kept below it) from s_hi (above it)."""
    if s_lo.max() <= s_hi.min():
        return 0.5 * (s_lo.max() + s_hi.min())
    v = np.concatenate([s_lo, s_hi])
    is_hi = np.concatenate([np.zeros(len(s_lo), bool), np.ones(len(s_hi), bool)])
    o = np.argsort(v, kind="stable")
    v, is_hi = v[o], is_hi[o]
    # a split after k points: the hi ones among them and the lo ones after are wrong
    wrong = np.cumsum(is_hi) + (len(s_lo) - np.cumsum(~is_hi))
    k = int(np.argmin(wrong))
    return 0.5 * (v[k] + v[min(k + 1, len(v) - 1)])


def clip_poly(poly, d, thr):
    """The part of a convex polygon (list of points) where p.d <= thr (Sutherland-Hodgman: the winding kept)."""
    out = []
    n = len(poly)
    for i in range(n):
        p, q = poly[i], poly[(i + 1) % n]
        sp, sq = p @ d - thr, q @ d - thr
        if sp <= 0:
            out.append(p)
        if (sp < 0 < sq) or (sq < 0 < sp):
            out.append(p + (q - p) * (sp / (sp - sq)))
    return out


def allowed_mtl(L, kind):
    """A bool per collision material id: the ones an object of this kind may take."""
    _, cls, mat = KINDS[kind]
    allow = C_ALLOW.get((cls, mat)) or C_ALLOW.get((cls, WOOD)) or ()
    n = int(L.cM.max()) + 1
    return np.array([any(a in L.mtl.get(m, "").lower() for a in allow) for m in range(n)])


def assign_cform(L, TT, allow):
    """The level's collision triangles that are the objects': each non-ground one lying mostly (half its points or more)
    on the objects' render triangles. One on a single object is that object's whole; one shared (a fence's long quad
    over several of its pieces, a quad that runs on past the object into the level) is cut along the lines that part
    its points by whose they are, into polygons of each object's (and the level's, which stay), so that what an object
    takes with it when it breaks is exactly what was under it.
    allow: per object, a bool per collision material id (allowed_mtl).
    -> ({tri: obj} whole, [tri] replaced, [(verts (3, 3), src tri, obj or -1)] new)"""
    lo_o = np.array([T.reshape(-1, 3).min(0) for T in TT]) - C_ON
    hi_o = np.array([T.reshape(-1, 3).max(0) for T in TT]) + C_ON
    cand = set()
    for oi in range(len(TT)):
        c = cform_overlap(L, lo_o[oi], hi_o[oi])
        cand.update(c[~L.c_ground[c]].tolist())
    whole, replaced, new = {}, [], []
    for t in sorted(cand):
        V = L.cV[L.cI[t]]
        A, B, C = V
        nrm = np.cross(B - A, C - A)
        area = 0.5 * np.linalg.norm(nrm)
        if area < 1e-6:
            continue
        nrm /= 2 * area
        owners = np.nonzero(((lo_o <= L.c_hi[t]) & (hi_o >= L.c_lo[t])).all(1))[0]
        owners = owners[[bool(allow[o][L.cM[t]]) for o in owners]] if len(owners) else owners
        if not len(owners):
            continue
        edge = max(np.linalg.norm(B - A), np.linalg.norm(C - B), np.linalg.norm(A - C))
        S = tri_grid(int(np.clip(math.ceil(edge / C_STEP), 2, 24))) @ V
        D = np.stack([pt_tri_dist(S, TT[o]) for o in owners])
        if (D <= C_ON).any(0).mean() < 0.5:
            continue  # the level's (a wall a fence stands against): left alone
        lab = np.where((D <= C_ON).any(0), D.argmin(0), -1)
        cnt = np.bincount(lab[lab >= 0], minlength=len(owners))
        keep = cnt >= max(2, 0.03 * len(S))
        if not keep.any():
            continue
        D = np.where(keep[:, None], D, np.inf)
        lab = np.where((D <= C_ON).any(0), D.argmin(0), -1)
        labels = sorted(set(lab.tolist()))
        if len(labels) == 1 or (labels[0] == -1 and len(labels) == 2 and (lab == labels[1]).mean() >= 0.9):
            whole[t] = int(owners[labels[-1]])
            continue
        cent = {a: S[lab == a].mean(0) for a in labels}
        cut = {}
        for i, a in enumerate(labels):
            for b in labels[i + 1:]:
                d = cent[b] - cent[a]
                d = d - nrm * (d @ nrm)
                dl = np.linalg.norm(d)
                if dl < 1e-6:
                    continue
                d /= dl
                cut[a, b] = (d, best_split(S[lab == a] @ d, S[lab == b] @ d))
        replaced.append(t)
        for a in labels:
            poly = [A, B, C]
            for (x, y), (d, thr) in cut.items():
                if a == x:
                    poly = clip_poly(poly, d, thr)
                elif a == y:
                    poly = clip_poly(poly, -d, -thr)
                if len(poly) < 3:
                    break
            for k in range(1, len(poly) - 1):
                tri = np.array([poly[0], poly[k], poly[k + 1]])
                if np.linalg.norm(np.cross(tri[1] - tri[0], tri[2] - tri[0])) > 2e-4:
                    new.append((tri, t, int(owners[a]) if a >= 0 else -1))
    return whole, replaced, new


# ---------------------------------------------------------------------------------------------------------------- level
def build_level(name, args):
    t0 = time.time()
    L = LevelData(name)
    pieces = kind_pieces(L, set(TEX_KIND.values()) | {"glass"})  # E61: the panes too
    poles = make_poles(L, pieces)
    # what rides on a pole is not an object of its own
    rider_keys = set()
    for o in poles:
        for p in o.riders:
            rider_keys.update((p.vis.i, int(j)) for j in p.sel)
    panels = make_panels(L, pieces)
    lamps = make_lamps(L, pieces)
    # a lamp's housing a pole took as a rider stays the pole's (the lamp is linked to it below)
    for o in lamps:
        o.parts = [p for p in o.parts if not any((p.vis.i, int(j)) in rider_keys for j in p.sel)]
    lamps = [o for o in lamps if o.parts]
    panels = [o for o in panels if not any((p.vis.i, int(j)) in rider_keys for p in o.parts for j in p.sel)]
    wires = make_wires(L, pieces, poles)
    glass = make_glass(L, pieces)  # E61: last (the links count the others by their places)
    objs = poles + panels + lamps + wires + glass
    print(f"{name}: poles {len(poles)}, fence pieces {len(panels)}, lamps {len(lamps)}, wires {len(wires)}, "
          f"panes of glass {len(glass)} ({time.time() - t0:.1f} s)")
    # lamps on a pole ride on it when it falls: linked
    pole_tops = []
    for o in poles:
        T = o.tris()
        T = T[T[:, :, 1].max(1) > min(o.h_cut.values())]
        pole_tops.append(T)
    base_l = len(poles) + len(panels)
    for li, o in enumerate(lamps):
        T = o.tris()
        for pi, Tp in enumerate(pole_tops):
            if len(Tp) and touches(T, Tp, 0.06):
                poles[pi].links.append(base_l + li)
                o.on_pole = pi
                break
    base_w = base_l + len(lamps)
    for wi, o in enumerate(wires):
        for pi in o.wire_poles:
            poles[pi].links.append(base_w + wi)
    if args.stats:
        for o in poles[:12]:
            T = o.tris()
            print(f"   pole {KINDS[o.kind][0]:13s} seeds {len(o.seeds)} riders {len(o.riders)} tris {len(T)} "
                  f"h {T[:, :, 1].max() - min(o.h_cut.values()):.1f} cut {[round(v, 2) for v in o.h_cut.values()]} links {len(o.links)}")
        return None
    # ---- models, boxes, masses, collision, cuts
    models = Models(name)
    mass_of = {}
    recs = []
    for oi, o in enumerate(objs):
        cls, mat = KINDS[o.kind][1], KINDS[o.kind][2]
        T = o.tris()
        P = T.reshape(-1, 3)
        rec = dict(kind=o.kind, links=sorted(set(o.links)), lo=P.min(0), hi=P.max(0), top=-1, stump=-1, boxes=[],
                   mass=1.0, measure=0.0, h=0.0, r=0.0)
        if cls == POLE:
            seedT = [np.concatenate([p.T for p in s]) for s in o.seeds]
            tall = int(np.argmax([np.ptp(s.reshape(-1, 3)[:, 1]) for s in seedT]))
            hc = o.h_cut[tall]
            sec = section(seedT[tall], hc)
            ctr = sec.mean(0) if len(sec) else P[:, [0, 2]].mean(0)
            pivot = np.array([ctr[0], hc, ctr[1]])
            yaw = frame_of(np.concatenate([p.T for p in o.riders]).reshape(-1, 3) if o.riders else P, pivot)
            top, stump = [], []
            area_total, mass, rad = 0.0, 0.0, 0.0
            boxes_pts = []
            for s, parts in enumerate(o.seeds):
                h = o.h_cut[s]
                sec_pts, top_pts = [], []
                for p in parts:
                    key, Tp, UVp, Np = part_geom(p)
                    ta = clip(Tp, UVp, Np, h, True)
                    tb = clip(Tp, UVp, Np, h, False)
                    top.append((key, *ta))
                    stump.append((key, *tb))
                    sec_pts.append(section(Tp, h))
                    top_pts.append(ta[0].reshape(-1, 3))
                sp = np.concatenate(sec_pts) if sec_pts else np.zeros((0, 2))
                Hh = hull2(sp) if len(sp) >= 3 else np.zeros((0, 2))
                area = poly_area(Hh)
                key0 = (parts[0].vis.tex, parts[0].vis.shader)
                if len(Hh) >= 3:
                    sg = winding_sign(parts[0].T, parts[0].vis.N[parts[0].sel] if parts[0].vis.N is not None else flat_normals(parts[0].T, 1.0))
                    for down, dst in ((True, top), (False, stump)):
                        ct = cap_tris(Hh, h, down, sg)
                        uv = ct[:, :, [0, 2]] * 1.5
                        dst.append(((key0[0], "models\\model"), ct, uv, flat_normals(ct, sg)))
                    rad = max(rad, math.sqrt(area / math.pi))
                area_total += area
                above = np.concatenate(top_pts)
                if len(above) >= 4:
                    c, hh, R = obb(above)
                    length = 2 * hh.max()
                    mass += max(area, 0.004) * length * DENSITY[mat] * (0.85 if mat == WOOD else 0.6 if mat == CONCRETE else 0.25)
                    boxes_pts.append(above)
            rider_pts = []
            for p in o.riders:
                key, Tp, UVp, Np = part_geom(p)
                top.append((key, Tp, UVp, Np))
                c, hh, R = obb(Tp.reshape(-1, 3))
                mass += min(8 * hh.prod() * 0.08 * DENSITY[METAL], 120.0)
                rider_pts.append(Tp.reshape(-1, 3))
            if rider_pts:
                boxes_pts.append(np.concatenate(rider_pts))
            rec["top"] = build_model(o, top, pivot, yaw, models)
            rec["stump"] = build_model(o, stump, pivot, yaw, models)
            rec["measure"] = area_total
            rec["mass"] = max(mass, 5.0)
            rec["h"] = float(P[:, 1].max() - hc)
            rec["r"] = rad
            for bp in boxes_pts[:6]:
                c, hh, R = obb(bp)
                rec["boxes"].append((c, hh, R))
        else:
            hc = P[:, 1].min()
            ctr = (P.min(0) + P.max(0)) * 0.5
            pivot = np.array([ctr[0], hc, ctr[2]])
            yaw = frame_of(P, pivot)
            geo = [part_geom(p) for p in o.parts]
            rec["top"] = build_model(o, geo, pivot, yaw, models) if cls not in (WIRE, PANE) else -1
            Pb = P
            if cls == PANEL:
                # its body's box stays out of the ground it is dug into (ODE would throw it out)
                cand = L.cform_crossing(ctr[0], ctr[2])
                g = ground_at(L, ctr[0], ctr[2], P[:, 1].max(), cand[~L.c_ground[cand]])
                if g > -1e8 and P[:, 1].min() < g + TOUCH and P[:, 1].max() > g + 0.2:
                    Pb = P.copy()
                    Pb[:, 1] = np.maximum(Pb[:, 1], g + TOUCH)
            c, hh, R = obb(Pb)
            rec["boxes"].append((c, hh, R))
            if cls == PANEL:
                L2 = (P - c) @ R.T
                ext = L2.max(0) - L2.min(0)
                face = float(np.sort(ext)[1] * np.sort(ext)[2])
                thick = {WOOD: 0.04, CONCRETE: 0.16, METAL: 0.004}[mat]
                rec["measure"] = face
                rec["mass"] = max(face * thick * DENSITY[mat] * (0.05 if o.kind == KIND["mesh_fence"] else 1.0), 1.0)
            elif cls == LAMP:
                rec["mass"] = float(np.clip(8 * hh.prod() * 300.0, 2.0, 40.0))
            elif cls == PANE:
                rec["measure"] = float(tri_area(T).sum())
                rec["mass"] = max(rec["measure"] * 0.005 * DENSITY[GLASS], 0.1)
            else:
                rec["mass"] = 5.0
            rec["h"] = float(P[:, 1].max() - hc)
        rec["pivot"], rec["yaw"] = pivot, yaw
        Rw = rot_y(yaw)
        rec["boxes"] = [((c - pivot) @ Rw.T, hh, R @ Rw.T) for c, hh, R in rec["boxes"]]
        if rec["top"] >= 0:
            mass_of[rec["top"]] = rec["mass"]
        rec["cuts"] = render_cuts(o)
        recs.append(rec)
    # collision (not a wire's: it has none of its own worth taking)
    solid = [oi for oi, o in enumerate(objs) if KINDS[o.kind][1] != WIRE and len(o.tris())]
    allow_k = {}
    for oi in solid:
        if objs[oi].kind not in allow_k:
            allow_k[objs[oi].kind] = allowed_mtl(L, objs[oi].kind)
    whole, replaced, new = assign_cform(L, [objs[oi].tris() for oi in solid], [allow_k[objs[oi].kind] for oi in solid])
    for t, k in whole.items():
        recs[solid[k]].setdefault("cform", []).append(t)
    for n, (_, _, k) in enumerate(new):
        if k >= 0:
            recs[solid[k]].setdefault("cform", []).append(len(L.cI) + n)
    models.write(mass_of)
    # ---- write
    b = bytearray(b"PMS1")
    b += struct.pack("<I", 2) + szs(name)  # 2: the collision triangles cut between objects (after the links)
    b += struct.pack("<II", len(L.cV), len(L.cI))
    b += struct.pack("<I", len(KINDS))
    for kn, cls, mat in KINDS:
        b += szs(kn) + struct.pack("<BB", cls, mat)
    b += struct.pack("<I", len(models.items))
    for m in range(len(models.items)):
        b += szs(models.vis(m))
    all_c, all_cut, all_link = [], [], []
    b += struct.pack("<I", len(recs))
    for rec in recs:
        cf = sorted(rec.get("cform", []))
        b += struct.pack("<BBHff", rec["kind"], 0, 0, rec["measure"], rec["mass"])
        b += struct.pack("<3ff", *rec["pivot"], rec["yaw"])
        b += struct.pack("<ii", rec["top"], rec["stump"])
        b += struct.pack("<3f3fff", *rec["lo"], *rec["hi"], rec["h"], rec["r"])
        b += struct.pack("<B", len(rec["boxes"]))
        for c, hh, R in rec["boxes"]:
            b += struct.pack("<3f3f9f", *c, *hh, *R.reshape(-1))
        b += struct.pack("<II", len(all_c), len(cf))
        all_c += cf
        b += struct.pack("<II", len(all_cut), len(rec["cuts"]))
        all_cut += rec["cuts"]
        b += struct.pack("<II", len(all_link), len(rec["links"]))
        all_link += rec["links"]
    b += struct.pack("<I", len(all_c)) + np.asarray(all_c, "<u4").tobytes()
    b += struct.pack("<I", len(all_cut))
    for fast, ib, off in all_cut:
        b += struct.pack("<II", (fast << 31) | ib, off)
    b += struct.pack("<I", len(all_link)) + np.asarray(all_link, "<u2").tobytes()
    # v2: the level's collision triangles cut between objects go (at load), their pieces come in after the level's
    # (numbered from nt on in the objects' lists; a piece of no object's is the level's and stays)
    b += struct.pack("<I", len(replaced)) + np.asarray(sorted(replaced), "<u4").tobytes()
    b += struct.pack("<I", len(new))
    for tri, src, _ in new:
        b += struct.pack("<I9f", src, *tri.reshape(-1))
    out = GEN / "levels" / name / "level.pms"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(bytes(b))
    print(f"   wrote {out.relative_to(ROOT)} ({len(b) / 1e6:.2f} MB): {len(recs)} objects, {len(models.items)} models, "
          f"{len(all_c)} collision tris ({len(replaced)} cut into {len(new)}), {len(all_cut)} render tris cut ({time.time() - t0:.1f} s)")
    if args.preview:
        preview(name, L, objs, recs, args.preview)
    return recs


def szs(s):
    return s.encode("cp1251") + b"\0"


def preview(name, L, objs, recs, n):
    """Wireframes of the first n poles: top (red), stump (blue), riders (orange), cform (green)."""
    poles = [k for k, r in enumerate(recs) if KINDS[r["kind"]][1] == POLE][:n]
    S, per = 420, 3
    rows = (len(poles) + per - 1) // per
    img = Image.new("RGB", (S * 2 * per, (S + 24) * rows), (20, 20, 20))
    d = ImageDraw.Draw(img)
    for slot, k in enumerate(poles):
        col, oy = slot % per, (slot // per) * (S + 24)
        o, r = objs[k], recs[k]
        T = o.tris()
        P = T.reshape(-1, 3)
        lo, hi = P.min(0), P.max(0)
        span = max((hi - lo).max(), 1.0) * 1.05
        cuts = list(o.h_cut.values())
        for vi, (a, bb) in enumerate(((0, 1), (2, 1))):
            ox = (col * 2 + vi) * S

            def pr(p):
                return ox + (p[a] - lo[a]) / span * S, (hi[1] - p[1]) / span * S + 10 + oy
            rider_rows = set((p.vis.i, int(j)) for p in o.riders for j in p.sel)
            for t in r.get("cform", []):
                d.polygon([pr(q) for q in L.cV[L.cI[t]]], outline=(40, 120, 50))
            for p in o.parts:
                for j in p.sel:
                    t = p.vis.T[j]
                    c = (255, 160, 40) if (p.vis.i, int(j)) in rider_rows else (220, 70, 70)
                    d.polygon([pr(q) for q in t], outline=c)
            for h in cuts:
                y = (hi[1] - h) / span * S + 10 + oy
                d.line([(ox, y), (ox + S, y)], fill=(80, 140, 255))
        d.text((col * 2 * S + 4, S + 6 + oy), f"#{k} {KINDS[r['kind']][0]} {r['mass']:.0f} kg r {r['r']:.2f}", fill=(255, 255, 255))
    out = ROOT / "_gen" / f"statics_{name}_poles.png"
    img.save(out)
    print("   preview", out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("levels", nargs="*")
    ap.add_argument("--stats", action="store_true", help="count only, write nothing")
    ap.add_argument("--preview", type=int, default=0, help="draw the first N poles")
    args = ap.parse_args()
    for name in args.levels or LEVELS:
        try:
            build_level(name, args)
        except Exception as e:  # a level not in the archives
            print(f"{name}: skipped ({type(e).__name__}: {e})")


if __name__ == "__main__":
    main()

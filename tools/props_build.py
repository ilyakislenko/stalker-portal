r"""World destructibility E57: the game's physics props (meshes\physics\ and meshes\objects\dynamics\: crates, barrels,
bottles, furniture, junk) cut into pieces they break into - each piece the prop's own surface inside a Voronoi cell, in its
own textures and shaders, made a thin slab (a plank's, a sheet's, a pane's thickness) with walls along the cut. The engine
(portal_mod_props.cpp, E57) reads the pieces' frames, boxes and masses from props.bin and lets them fly as bodies when the
prop breaks. Not cut: doors, lamps, anomalies, bodies, fences (other tracks), equipment_cache (stash markers), the game's
own broken parts (prt\).

  python tools/props_build.py [--only physics\box\box_1a ...] [--list]
  in:  _gen/_cache/meshes/physics/, objects/dynamics/ (tools/xrdb_unpack.py from the user's own game archives; unpacked
       when missing)
  out: _gen/gamedata/meshes/portal_mod/props/<piece_dir>/<k>.ogf, _gen/gamedata/meshes/portal_mod/props/props.bin

props.bin: b"PMPR", u32 version 2, u32 props; a prop: its visual (cp1251, zero-ended: "physics\box\box_1a"), its game
material (zero-ended: its heaviest bone's, "objects\small_box"; empty if none), u8 material (MATS), u8 pieces, f32 mass
(the bones' sum, kg), f32 size (its box's diagonal, m); a piece: 3 f32 its centre in the prop's frame, 9 f32 its box's
axes (rows i, j, k), 3 f32 the box's half sizes, f32 mass, f32 surface area (m2).
OGF layout from OGSR (xr_3da/fmesh.h, Layers/xrRender/SkeletonCustom.cpp, FProgressive.cpp; bone.h for S_IKDATA).
"""
import argparse
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from destruct_build import write_piece_ogf  # noqa: E402

GAME = Path(r"E:\Games\S.T.A.L.K.E.R. Shadow of Chernobyl")
CACHE = ROOT / "_gen" / "_cache"
OUT = ROOT / "_gen" / "gamedata" / "meshes" / "portal_mod" / "props"
CATS = ["box", "balon", "decor", "small_trash", "large_trash", "stol", "stul", "krovati", "shkaf", "keyboard", "technica"]
MATS = ["wood", "metal", "glass", "plastic", "cloth", "stone"]  # portal_mod_props.cpp MAT_KEY
THICK = {"wood": 0.022, "metal": 0.005, "glass": 0.004, "plastic": 0.008, "cloth": 0.01, "stone": 0.03}
DENSITY = {"wood": 600.0, "metal": 7800.0, "glass": 2500.0, "plastic": 1100.0, "cloth": 400.0, "stone": 2200.0}
MAX_MASS, MAX_SIZE, MIN_SIZE = 400.0, 4.5, 0.06  # kg, m: a container or a safe stays whole, a cartridge too small
VF_1L, VF_2L = 0x12071980, 0x240E3300


# ---------------------------------------------------------------- reading
def chunks(b):
    i = 0
    while i + 8 <= len(b):
        cid, size = struct.unpack_from("<II", b, i)
        yield cid & 0x7FFFFFFF, b[i + 8:i + 8 + size]
        i += 8 + size


def cstr(b, i):
    j = b.index(b"\0", i)
    return b[i:j].decode("cp1251", "replace"), j + 1


def read_child(b):
    """One mesh of a skeleton: (texture, shader, P, N, UV, triangles) or None (another vertex format)."""
    tex = shd = None
    P = N = UV = idx = None
    swi = None
    for cid, data in chunks(b):
        if cid == 2:
            tex, i = cstr(data, 0)
            shd, _ = cstr(data, i)
        elif cid == 3:
            fmt, n = struct.unpack_from("<II", data, 0)
            if fmt == VF_1L:
                a = np.frombuffer(data[8:8 + n * 60], dtype=[("p", "<3f4"), ("n", "<3f4"), ("t", "<3f4"), ("b", "<3f4"),
                                                             ("uv", "<2f4"), ("m", "<u4")])
            elif fmt == VF_2L:
                a = np.frombuffer(data[8:8 + n * 64], dtype=[("m", "<2u2"), ("p", "<3f4"), ("n", "<3f4"), ("t", "<3f4"),
                                                             ("b", "<3f4"), ("w", "<f4"), ("uv", "<2f4")])
            else:
                return None
            P, N, UV = a["p"].astype(np.float64), a["n"].astype(np.float64), a["uv"].astype(np.float64)
        elif cid == 4:
            n = struct.unpack_from("<I", data, 0)[0]
            idx = np.frombuffer(data[4:4 + 2 * n], dtype="<u2").astype(np.int64)
        elif cid == 6:  # SWIDATA: 4 reserved u32, count, (offset u32, tris u16, verts u16) - the most detailed window
            cnt = struct.unpack_from("<I", data, 16)[0]
            ws = [struct.unpack_from("<IHH", data, 20 + 8 * k) for k in range(cnt)]
            swi = max(ws, key=lambda w: w[1]) if ws else None
    if P is None or idx is None or tex is None:
        return None
    if swi:
        idx = idx[swi[0]:swi[0] + swi[1] * 3]
    T = idx[:len(idx) // 3 * 3].reshape(-1, 3)
    T = T[(T < len(P)).all(1)]
    return tex, shd, P, N, UV, T


def read_ik(data, nbones):
    """The bones' game materials and masses (S_IKDATA)."""
    out, i = [], 0
    for _ in range(nbones):
        if i + 4 > len(data):
            break
        vers = struct.unpack_from("<I", data, i)[0] & 0xFFFF
        mtl, i = cstr(data, i + 4)
        i += 112 + 4 + 48 + 4 * 5 + (4 if vers > 0 else 0) + 24
        mass = struct.unpack_from("<f", data, i)[0]
        i += 16
        out.append((mtl.lower(), mass))
    return out


def read_prop(path):
    b = path.read_bytes()
    kids, nb, ik = [], 0, b""
    for cid, data in chunks(b):
        if cid == 9:
            for _, sub in chunks(data):
                k = read_child(sub)
                if k:
                    kids.append(k)
        elif cid == 13:
            nb = struct.unpack_from("<I", data, 0)[0]
        elif cid == 16:
            ik = data
    return kids, read_ik(ik, nb) if ik else []


# what the textures and the bones' materials get wrong (seen in the lab: the gas bottle broke to two AK rounds as plastic)
NAME_MAT = {"balon_01": "metal", "bomb_01": "metal", "konteyner_01": "metal", "konteyner_02": "metal", "konteyner_03": "metal",
            "ognetushitel": "metal", "monolith_generator": "metal", "mysor_korzina_1": "metal", "item_samopal": "metal",
            "divan_01": "cloth", "komp_klava": "plastic", "expl_dinamit": "wood"}


def material(kids, ik):
    names = " ".join(m for m, _ in ik)
    texs = " ".join(t.lower() for t, *_ in kids)
    # all its textures from one folder say it plainest (box_wood_01: planks, though it sounds as objects\concrete_box)
    folders = {t.lower().split("\\")[0] for t, *_ in kids}
    for f, mat in (("wood", "wood"), ("glass", "glass"), ("mtl", "metal")):
        if folders == {f}:
            return mat
    # by the bones' game materials first, the textures after
    for key, mat in (("glass", "glass"), ("bottle", "glass"), ("wood", "wood"), ("metal", "metal"), ("tin", "metal"),
                     ("plastic", "plastic"), ("cloth", "cloth"), ("bag", "cloth"), ("stone", "stone"), ("concrete", "stone")):
        if key in names:
            return mat
    if "glas" in texs:
        return "glass"
    if "wood" in texs:
        return "wood"
    if "mtl" in texs or "metal" in texs:
        return "metal"
    return "plastic"


# ---------------------------------------------------------------- cutting
def clip_poly(poly, nrm, d):
    """Sutherland-Hodgman: keep where dot(p, nrm) <= d; poly: list of (p, n, uv) rows (arrays of 8)."""
    out = []
    m = len(poly)
    for k in range(m):
        a, b = poly[k], poly[(k + 1) % m]
        da, db = a[:3] @ nrm - d, b[:3] @ nrm - d
        if da <= 0:
            out.append(a)
        if (da <= 0) != (db <= 0):
            t = da / (da - db)
            out.append(a + (b - a) * t)
    return out


def cut(P, N, UV, T, seeds):
    """The surface into the seeds' Voronoi cells: per cell, a list of triangles of rows (p, n, uv)."""
    V = np.concatenate([P, N, UV], 1)
    cell = np.argmin(((P[:, None, :] - seeds[None]) ** 2).sum(2), 1)
    out = [[] for _ in seeds]
    for t in T:
        c = cell[t]
        if c[0] == c[1] == c[2]:
            out[c[0]].append(V[t])
            continue
        for i in set(c.tolist()) | set(range(len(seeds))):
            poly = [V[t[0]], V[t[1]], V[t[2]]]
            for j in range(len(seeds)):
                if j == i or not poly:
                    continue
                nrm = seeds[j] - seeds[i]
                poly = clip_poly(poly, nrm, nrm @ (seeds[i] + seeds[j]) / 2)
            if len(poly) >= 3:
                for k in range(1, len(poly) - 1):
                    out[i].append(np.array([poly[0], poly[k], poly[k + 1]]))
    return out


def surface_samples(P, T, n, rng):
    a = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1) / 2
    if a.sum() <= 0:
        return P[rng.integers(0, len(P), n)]
    k = rng.choice(len(T), n, p=a / a.sum())
    r1, r2 = rng.random(n), rng.random(n)
    s = np.sqrt(r1)
    w0, w1, w2 = 1 - s, s * (1 - r2), s * r2
    return w0[:, None] * P[T[k, 0]] + w1[:, None] * P[T[k, 1]] + w2[:, None] * P[T[k, 2]]


def seeds_for(P, T, K, rng):
    X = surface_samples(P, T, 3000, rng)
    S = X[rng.choice(len(X), K, replace=False)]
    for _ in range(10):  # Lloyd on the surface: pieces of a size
        lab = np.argmin(((X[:, None, :] - S[None]) ** 2).sum(2), 1)
        for k in range(K):
            if (lab == k).any():
                S[k] = X[lab == k].mean(0)
    return S + rng.normal(0, 1e-4, S.shape)


def slab(tris, t):
    """Triangles of rows (p, n, uv) made a slab t thick: the face, a copy t behind it reversed, walls along its open
    edges. Returns P, N, UV, idx."""
    F = np.array(tris)  # (m, 3, 8)
    p, n, uv = F[:, :, :3], F[:, :, 3:6], F[:, :, 6:8]
    n = n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
    # the faces' winding as the game's: cross(v1 - v0, v2 - v0) along the normal
    g = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    flip = (g * n.mean(1)).sum(1) < 0
    p[flip], n[flip], uv[flip] = p[flip][:, ::-1], n[flip][:, ::-1], uv[flip][:, ::-1]
    back_p = p[:, ::-1] - n[:, ::-1] * t
    Ps, Ns, UVs = [p.reshape(-1, 3), back_p.reshape(-1, 3)], [n.reshape(-1, 3), -n[:, ::-1].reshape(-1, 3)], \
        [uv.reshape(-1, 2), uv[:, ::-1].reshape(-1, 2)]
    # open edges: an edge (welded at 0.1 mm) used once
    key = np.round(p / 1e-4).astype(np.int64)
    edges = {}
    for f in range(len(p)):
        for e in range(3):
            a, b = tuple(key[f, e]), tuple(key[f, (e + 1) % 3])
            edges.setdefault((min(a, b), max(a, b)), []).append((f, e))
    wp, wn, wuv = [], [], []
    for uses in edges.values():
        if len(uses) != 1:
            continue
        f, e = uses[0]
        a, b = p[f, e], p[f, (e + 1) % 3]
        na, nb = n[f, e], n[f, (e + 1) % 3]
        a2, b2 = a - na * t, b - nb * t
        side = np.cross(b - a, (na + nb) / 2)
        side /= max(np.linalg.norm(side), 1e-9)
        ua, ub = uv[f, e], uv[f, (e + 1) % 3]
        # the wall's quad: (b, a, a2), (b, a2, b2) - out of the slab
        for q, qu in (((b, a, a2), (ub, ua, ua)), ((b, a2, b2), (ub, ua, ub))):
            q = np.array(q)
            gq = np.cross(q[1] - q[0], q[2] - q[0])
            if gq @ side < 0:
                q, qu = q[::-1], qu[::-1]
            wp.append(q)
            wn.append(np.repeat(side[None], 3, 0))
            wuv.append(np.array(qu))
    if wp:
        Ps.append(np.array(wp).reshape(-1, 3))
        Ns.append(np.array(wn).reshape(-1, 3))
        UVs.append(np.array(wuv).reshape(-1, 2))
    P, N, UV = np.concatenate(Ps), np.concatenate(Ns), np.concatenate(UVs)
    # the same vertex once (position, normal and uv at 0.01 mm)
    key = np.round(np.concatenate([P, N, UV], 1) * 1e5).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return P[first], N[first], UV[first], inv.reshape(-1, 3)


def obb(P):
    c = (P.min(0) + P.max(0)) / 2
    X = P - P.mean(0)
    w, v = np.linalg.eigh(X.T @ X)
    R = v[:, ::-1].T  # rows: the axes, the longest first
    if np.linalg.det(R) < 0:
        R[2] = -R[2]
    Q = (P - c) @ R.T
    lo, hi = Q.min(0), Q.max(0)
    mid = (lo + hi) / 2
    c = c + mid @ R
    h = np.maximum((hi - lo) / 2, 0.012)
    return c, R, h


def piece_dir(rel):
    """Where a prop's pieces go under meshes\\portal_mod\\props (portal_mod_props.cpp piece_dir): physics\\box\\box_1a ->
    box\\box_1a, objects\\dynamics\\box\\box_wood_01 -> dynamics\\box\\box_wood_01."""
    parts = rel.lower().split("\\")
    if parts[0] == "physics":
        return Path(*parts[1:])
    return Path("dynamics", *parts[2:])


def build(rel, rng):
    path = CACHE / "meshes" / (rel.replace("\\", "/") + ".ogf")
    kids, ik = read_prop(path)
    if not kids:
        return None, "no mesh"
    allP = np.concatenate([k[2] for k in kids])
    size = float(np.linalg.norm(allP.max(0) - allP.min(0)))
    mass = float(sum(m for _, m in ik))
    mat = NAME_MAT.get(rel.split("\\")[-1].lower()) or material(kids, ik)
    if size > MAX_SIZE or mass > MAX_MASS:
        return None, f"stays whole ({size:.1f} m, {mass:.0f} kg)"
    if size < MIN_SIZE:
        return None, "too small"
    K = int(np.clip(round(4 + size * 12), 5, 10)) if mat == "glass" else int(np.clip(round(2.5 + size * 4.5), 3, 14))
    # the seeds on all the meshes' surface
    Tall, Pall, o = [], [], 0
    for _, _, P, _, _, T in kids:
        Tall.append(T + o)
        Pall.append(P)
        o += len(P)
    seeds = seeds_for(np.concatenate(Pall), np.concatenate(Tall), K, rng)
    t = THICK[mat]
    pieces = []  # per cell: {(tex, shader): tris}
    cells = [dict() for _ in range(K)]
    for tex, shd, P, N, UV, T in kids:
        for k, tris in enumerate(cut(P, N, UV, T, seeds)):
            if tris:
                cells[k].setdefault((tex, shd), []).extend(tris)
    out_dir = OUT / piece_dir(rel)
    total_area = 0.0
    built = []
    for k, cell in enumerate(cells):
        if not cell:
            continue
        area = 0.0
        geo = {}
        allp = []
        for key, tris in cell.items():
            F = np.array(tris)
            area += float(np.linalg.norm(np.cross(F[:, 1, :3] - F[:, 0, :3], F[:, 2, :3] - F[:, 0, :3]), axis=1).sum() / 2)
            tt = min(t, 0.15 * max(np.ptp(F[:, :, :3].reshape(-1, 3), 0).max(), 1e-3))
            geo[key] = slab(tris, tt)
            allp.append(geo[key][0])
        if area < 1e-5:
            continue
        allp = np.concatenate(allp)
        c, R, h = obb(allp)
        built.append((geo, c, R, h, area))
        total_area += area
    if not built:
        return None, "no pieces"
    if mass <= 0:
        mass = total_area * t * DENSITY[mat]
    gmtl = max(ik, key=lambda t: t[1])[0] if ik else ""
    body = b""
    nk = 0
    for geo, c, R, h, area in built:
        children = {}
        lo, hi = None, None
        for key, (P, N, UV, idx) in geo.items():
            P = P - c  # the piece's frame: its box's centre, the prop's axes (the box's own axes in props.bin)
            children[key] = ([P.astype(np.float32)], [N.astype(np.float32)], [UV.astype(np.float32)], [idx])
            lo = P.min(0) if lo is None else np.minimum(lo, P.min(0))
            hi = P.max(0) if hi is None else np.maximum(hi, P.max(0))
        m = max(mass * area / total_area, 0.05)
        write_piece_ogf(out_dir / f"{nk}.ogf", children, lo, hi, m)
        body += struct.pack("<3f9f3f2f", *c, *R.ravel(), *h, m, area)
        nk += 1
    rec = rel.lower().encode("cp1251") + b"\0" + gmtl.encode("cp1251") + b"\0" + struct.pack("<BBff", MATS.index(mat), nk, mass, size) + body
    return rec, f"{mat}, {nk} pieces, {mass:.1f} kg, {size:.2f} m"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    meshes = CACHE / "meshes"
    if not (meshes / "physics").exists() or not (meshes / "objects" / "dynamics").exists():
        subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "xrdb_unpack.py"), str(GAME), str(CACHE), "--only",
                        "meshes\\physics\\", "meshes\\objects\\dynamics\\"], check=True)
    rels = []
    for cat in CATS:
        for f in sorted((meshes / "physics" / cat).glob("*.ogf")):
            rels.append(f"physics\\{cat}\\{f.stem}")
    dyn = meshes / "objects" / "dynamics"
    for f in sorted(dyn.rglob("*.ogf")):
        if f.parent.name != "prt":  # the game's own broken parts
            rels.append("objects\\dynamics\\" + "\\".join(f.relative_to(dyn).with_suffix("").parts))
    if a.only:
        rels = [r for r in rels if r in a.only]
    if a.list:
        print("\n".join(rels))
        return
    rng = np.random.default_rng(57)
    recs = []
    for rel in rels:
        try:
            rec, note = build(rel, rng)
        except Exception as e:  # a prop the cut cannot take stays whole
            rec, note = None, f"error {e!r}"
        print(f"{rel:48s} {note}")
        if rec:
            recs.append(rec)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "props.bin").write_bytes(b"PMPR" + struct.pack("<II", 2, len(recs)) + b"".join(recs))
    print(f"{len(recs)} props cut, {OUT / 'props.bin'}")


if __name__ == "__main__":
    main()

"""The YakB-12.7 nose gun of the Mi-24 wreck by Kruglov's scientists (Wild Territory, l06_rostok) made detachable.
The T-800 rips it off and fires it (part 2, user 2026-11-23).
  python -I tools/heli_gun.py [--views]       (numpy; Pillow for --views)
  in:  the level's own files, unpacked from the game's archives by tools/xrdb_unpack.py:
       E:/dev/tmp/xrdb/levels/l06_rostok/level, level.geom, level.cform
  out: _gen/opt/l06_heli_nogun/levels/l06_rostok/level.geom   the level's geometry with the wreck's gun gone
       _gen/opt/l06_heli_nogun/levels/l06_rostok/level.cform  and its collision without the gun (left in, the
       prop sat inside the old gun's collision and a pull threw it sideways - heli_gun_rip take 03, 04)
       (deploy.py --heli-nogun installs both only for the takes: they replace the level's whole geometry)
       _gen/gamedata/meshes/portal_mod/yakb_prop.ogf           the same gun, posed as it sat on the wreck: a
       physic_object spawned at the printed point with zero angles stands exactly where the level's gun was
       _gen/gamedata/meshes/portal_mod/wpn_yakb.ogf            the same gun as a weapon's world model (muzzle +z)
       (never committed: the game's geometry)

The wreck is one MU model instance (visual type 11, TREE_PM: an xform, a GCONTAINER range of the level's shared
vertex and index buffers and an SWI list of detail levels). Its gun is two separate pieces of the mesh, barrels and
body (60 + 250 triangles at the top detail level); the turret ball behind them stays, so the nose reads as torn
open. The gun is hidden by collapsing every triangle of the whole index range whose three corners are gun vertices
(every detail level shares that range). In level.cform (v4: 447k vertices, 803k faces of 3 vertex indices + a
material/sector word) the gun's faces are those whose three corners lie on the gun's mesh (within 1 cm); they collapse
to a point the same way (OPCODE already finds 72 degenerate faces in this level's collision and lives with them).
The nose's pitot boom goes too (BOOM_*: it ran along the gun at chest height on the open side and kept the robot's
capsule 0.73 m off the gun): its triangles and faces inside the boom's box, plus its shaft's long ones from the root.
"""
import argparse
import struct
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from p2_gun_ogf import OGF_HEADER, OGF_TEXTURE, OGF_VERTICES, OGF_INDICES, OGF_CHILDREN, OGF_S_BONE_NAMES, \
    OGF_S_IKDATA, MT_SKELETON_GEOMDEF_ST, chunk, sz, header  # noqa: E402

SRC = Path(r"E:/dev/tmp/xrdb/levels/l06_rostok")
GEOM_OUT = ROOT / "_gen" / "opt" / "l06_heli_nogun" / "levels" / "l06_rostok" / "level.geom"
CFORM_OUT = GEOM_OUT.with_name("level.cform")
MESH_OUT = ROOT / "_gen" / "gamedata" / "meshes" / "portal_mod"
SHADER_KEY = "veh_mi24_fire"
MT_TREE_PM, MT_SKELETON_RIGID = 11, 10
VF_1W = 0x12071980
MASS = 25.0  # kg: a YakB-12.7 without its ammo box is ~45 kg; the dropped gun only needs to fall heavily
GRIP = 0.30  # the weapon's origin (the hand) this share of the gun's length from its back end ...
GRIP_DROP = 0.13  # ... and this far under its axis: the hand holds it from below, like a rifle's pistol grip
# the nose's air data boom (the pitot tube, 1.2 m up, 0.4 m to the open side of the gun, out past its muzzle): its
# collision stopped the robot 0.73 m off the gun's axis, its hands 0.5 m short (heli_gun_rip take 08) - it goes too,
# visual and collision, a stub left in the nose. The box in the gun's frame: along the muzzle's level direction from
# the gun's centre, toward the open side (the muzzle direction turned a quarter: z, -x), height in world y
BOOM_ALONG, BOOM_SIDE, BOOM_Y = (-0.30, 1.15), (0.28, 0.58), (1.02, 1.40)
DSIZE = {0: 4, 1: 8, 2: 12, 3: 16, 4: 4, 5: 4, 6: 4, 7: 8, 8: 4, 9: 8, 10: 8, 11: 4, 12: 8, 13: 4, 14: 4, 15: 4, 16: 8}


def chunks(buf, off, end):
    while off + 8 <= end:
        cid, size = struct.unpack_from("<II", buf, off)
        yield cid & 0x7FFFFFFF, off + 8, size
        off += 8 + size


def vertex_buffers(g, off):
    n = struct.unpack_from("<I", g, off)[0]
    p, out = off + 4, []
    for _ in range(n):
        decl = []
        while True:
            stream, o, t, _m, usage, _ui = struct.unpack_from("<HHBBBB", g, p)
            p += 8
            if stream == 0xFF:
                break
            decl.append((o, t, usage))
        vsize = max(o + DSIZE[t] for o, t, _u in decl)
        cnt = struct.unpack_from("<I", g, p)[0]
        out.append((p + 4, vsize, cnt, decl))
        p += 4 + vsize * cnt
    return out


def index_buffers(g, off):
    n = struct.unpack_from("<I", g, off)[0]
    p, out = off + 4, []
    for _ in range(n):
        cnt = struct.unpack_from("<I", g, p)[0]
        out.append((p + 4, cnt))
        p += 4 + 2 * cnt
    return out


def swi_lists(g, off):
    n = struct.unpack_from("<I", g, off)[0]
    p, out = off + 4, []
    for _ in range(n):
        p += 16
        k = struct.unpack_from("<I", g, p)[0]
        out.append([struct.unpack_from("<IHH", g, p + 4 + 8 * i) for i in range(k)])
        p += 4 + 8 * k
    return out


def find_wreck(b):
    top = {c: (o, s) for c, o, s in chunks(b, 0, len(b))}
    o, s = top[2]
    n = struct.unpack_from("<I", b, o)[0]
    shaders = [x.decode("cp1251") for x in b[o + 4:o + s].split(b"\0")[:n]]
    o, s = top[3]
    hits = []
    for vid, vo, vs in chunks(b, o, o + s):
        sub = {c: (oo, ss) for c, oo, ss in chunks(b, vo, vo + vs)}
        if 1 not in sub or sub[1][1] != 44:
            continue
        ver, typ, shid = struct.unpack_from("<BBH", b, sub[1][0])
        if ver == 4 and typ == MT_TREE_PM and SHADER_KEY in shaders[shid]:
            hits.append((vid, sub, shaders[shid]))
    if len(hits) != 1:
        sys.exit(f"expected one {SHADER_KEY} MU instance, found {[h[0] for h in hits]}")
    vid, sub, shader = hits[0]
    xf = np.array(struct.unpack_from("<16f", b, sub[12][0]), dtype=np.float64).reshape(4, 4)
    gc = struct.unpack_from("<6I", b, sub[21][0])
    swi = struct.unpack_from("<I", b, sub[20][0])[0]
    return vid, shader, xf, gc, swi


def decode_vertices(g, vb, first, count):
    p, vsize, _n, decl = vb
    if [(o, t, u) for o, t, u in decl] != [(0, 2, 0), (12, 4, 3), (16, 4, 6), (20, 4, 7), (24, 7, 5)]:
        sys.exit(f"unexpected vertex format {decl}")
    raw = np.frombuffer(g, np.uint8, vsize * count, p + vsize * first).reshape(count, vsize)
    pos = raw[:, 0:12].copy().view("<f4").reshape(-1, 3).astype(np.float64)

    def unpack(col):  # D3DCOLOR bytes B, G, R, A; xrLC packs (x, y, z, hemi) as (R, G, B, A)
        c = raw[:, col:col + 4].astype(np.float64)
        return np.stack([c[:, 2], c[:, 1], c[:, 0]], 1) / 127.5 - 1.0

    tc = raw[:, 24:32].copy().view("<i2").reshape(-1, 4).astype(np.float64)
    uv = tc[:, :2] / 1024.0  # unpack_tc_base: 32 / 32768
    return pos, unpack(12), unpack(16), unpack(20), uv


def gun_components(pos, tris):
    """The gun's triangles: the mesh pieces ahead of the turret ball and under the pitot boom (local space)."""
    _, weld = np.unique(np.round(pos, 3), axis=0, return_inverse=True)
    weld = weld.reshape(-1)
    par = np.arange(weld.max() + 1)

    def root(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a

    for t in weld[tris]:
        a = root(t[0])
        par[root(t[1])] = a
        par[root(t[2])] = a
    troot = np.array([root(w) for w in weld[tris[:, 0]]])
    keep = np.zeros(len(tris), bool)
    pieces = []
    for r in np.unique(troot):
        sel = troot == r
        p = pos[np.unique(tris[sel])]
        lo, hi = p.min(0), p.max(0)
        if hi[2] < -6.8 and lo[1] < 1.2:
            keep |= sel
            pieces.append((int(sel.sum()), lo.round(2), hi.round(2)))
    return keep, weld, pieces


def rigid_ogf(P, N, T, B, UV, tris, texture, mass):
    """One-bone rigid skeleton (the world model of a weapon / a physic_object's visual), bone wpn_body at the origin,
    every vertex on it; the bone's box shape (the physics shell) is the mesh's bounds."""
    lo, hi = P.min(0), P.max(0)
    box = struct.pack("<9f3f3f", 1, 0, 0, 0, 1, 0, 0, 0, 1, *((lo + hi) / 2), *((hi - lo) / 2))
    bn = struct.pack("<I", 1) + sz("wpn_body") + sz("") + box
    ik = struct.pack("<I", 1) + sz("default_object")
    ik += struct.pack("<HH", 1, 0) + box + b"\0" * 16 + b"\0" * 32  # SBoneShape: box
    ik += struct.pack("<I", 0) + struct.pack("<12f", *([0, 0, 1, 1] * 3))  # SJointIKData: rigid
    ik += struct.pack("<2fI3f", 1, 1, 0, 0, 0, 0)
    ik += struct.pack("<3f3f", 0, 0, 0, 0, 0, 0)
    ik += struct.pack("<f3f", mass, *((lo + hi) / 2))
    verts = bytearray(struct.pack("<II", VF_1W, len(P)))
    for v in range(len(P)):
        verts += struct.pack("<12f2fI", *P[v], *N[v], *T[v], *B[v], UV[v][0], UV[v][1], 0)
    idx = struct.pack("<I", tris.size) + struct.pack(f"<{tris.size}H", *tris.reshape(-1).tolist())
    child = chunk(OGF_HEADER, header(MT_SKELETON_GEOMDEF_ST, P))
    child += chunk(OGF_TEXTURE, sz(texture) + sz("models\\model"))
    child += chunk(OGF_VERTICES, bytes(verts)) + chunk(OGF_INDICES, idx)
    ogf = chunk(OGF_HEADER, header(MT_SKELETON_RIGID, P))
    ogf += chunk(OGF_CHILDREN, chunk(0, child))
    ogf += chunk(OGF_S_BONE_NAMES, bn)
    ogf += chunk(OGF_S_IKDATA, ik)
    return ogf


def boom_mask(W, c, dh, along=BOOM_ALONG):
    """Which world points W lie in the nose boom's box (the gun's centre c, the muzzle's level direction dh)."""
    side = np.array([dh[2], 0.0, -dh[0]])
    q = W - c
    a, s, y = q @ dh, q @ side, W[:, 1]
    return ((a >= along[0]) & (a <= along[1]) & (s >= BOOM_SIDE[0]) & (s <= BOOM_SIDE[1])
            & (y >= BOOM_Y[0]) & (y <= BOOM_Y[1]))


def cut_cform(Pw, c, dh):
    """level.cform with the faces lying on the gun's mesh (world-space vertices Pw) and the nose boom's collapsed."""
    b = (SRC / "level.cform").read_bytes()
    ver, nv, nf = struct.unpack_from("<III", b, 0)
    if ver != 4 or len(b) != 36 + nv * 12 + nf * 16:
        sys.exit(f"unexpected level.cform: version {ver}, {nv} vertices, {nf} faces, {len(b)} bytes")
    V = np.frombuffer(b, "<f4", nv * 3, 36).reshape(-1, 3).astype(np.float64)
    F = np.frombuffer(b, "<u4", nf * 4, 36 + nv * 12).reshape(-1, 4).copy()
    lo, hi = Pw.min(0) - 0.02, Pw.max(0) + 0.02
    cand = np.nonzero(np.all((V >= lo) & (V <= hi), axis=1))[0]
    on = np.zeros(nv, bool)
    for i in cand:
        on[i] = np.min(np.linalg.norm(Pw - V[i], axis=1)) < 0.01
    hit = on[F[:, :3]].all(axis=1)
    # (the boom's collision is a few long faces from its root deep in the nose, 0.69 m behind the gun's centre, to its
    # tip: the box from 0.75 m back, and only faces longer than 0.5 m along it - the nose's own faces by the root are
    # short)
    near = np.nonzero(np.linalg.norm(V[:, [0, 2]] - c[[0, 2]], axis=1) < 3)[0]
    boom = np.zeros(nv, bool)
    boom[near] = boom_mask(V[near], c, dh, along=(-0.75, BOOM_ALONG[1]))
    span = np.ptp((V[F[:, :3]] - c) @ dh, axis=1)
    tipv = np.zeros(nv, bool)
    tipv[near] = boom_mask(V[near], c, dh)
    bhit = ((boom[F[:, :3]].all(axis=1) & (span > 0.5)) | tipv[F[:, :3]].all(axis=1)) & ~hit
    print(f"  cform: the nose boom's {int(bhit.sum())} faces collapsed too")
    hit |= bhit
    F[hit, 1] = F[hit, 0]
    F[hit, 2] = F[hit, 0]
    out = b[:36 + nv * 12] + F.astype("<u4").tobytes()
    assert len(out) == len(b)
    CFORM_OUT.write_bytes(out)
    print(f"wrote {CFORM_OUT}: {int(hit.sum())} faces collapsed ({int(on.sum())} of {len(cand)} vertices in the gun's "
          f"box lie on its mesh), materials {sorted(set((F[hit, 3] & 0x3FFF).tolist()))}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--views", action="store_true", help="also draw the cut and the two models to _gen/heli_gun_*.png")
    args = ap.parse_args()
    b = (SRC / "level").read_bytes()
    g = (SRC / "level.geom").read_bytes()
    vid, shader, xf, gc, swi_i = find_wreck(b)
    vb_i, vb_off, vb_n, ib_i, ib_off, ib_n = gc
    texture = shader.split("/", 1)[1]
    gt = {c: (o, s) for c, o, s in chunks(g, 0, len(g))}
    vbs, ibs, swis = vertex_buffers(g, gt[9][0]), index_buffers(g, gt[10][0]), swi_lists(g, gt[11][0])
    pos, nrm, tan, bin_, uv = decode_vertices(g, vbs[vb_i], vb_off, vb_n)
    ip, _ = ibs[ib_i]
    lv = swis[swi_i][0]  # the top detail level: the first entry, its indices at the range's end
    top = np.frombuffer(g, "<u2", lv[1] * 3, ip + 2 * (ib_off + lv[0])).reshape(-1, 3).astype(np.int64)
    keep, weld, pieces = gun_components(pos, top)
    print(f"wreck: visual {vid}, {shader}, {vb_n} verts, {len(top)} tris at the top of {len(swis[swi_i])} levels")
    for n, lo, hi in pieces:
        print(f"  gun piece: {n} tris, local box {lo} .. {hi}")
    if sorted(n for n, _lo, _hi in pieces) != [60, 250]:
        sys.exit("the gun is not the two expected pieces (60 + 250 triangles) - look at --views")

    # ---- the level's geometry without the gun: every triangle of the instance's index range made of gun vertices
    # (welded by position, so duplicates the lower detail levels use count too) collapses to a point
    gun_keys = set(weld[np.unique(top[keep])].tolist())
    gun_v = np.array([w in gun_keys for w in weld])
    R0, t0 = xf[:3, :3], xf[3, :3]
    W = pos @ R0 + t0  # every vertex of the wreck in world space
    Gw = W[np.unique(top[keep])]
    gc_ = (Gw.min(0) + Gw.max(0)) / 2
    ax0 = np.linalg.svd(Gw - Gw.mean(0), full_matrices=False)[2][0]
    fr = pos[np.unique(top[keep])][:, 2] < pos[np.unique(top[keep])][:, 2].mean()
    if np.dot(Gw[fr].mean(0) - Gw[~fr].mean(0), ax0) < 0:
        ax0 = -ax0
    dh = np.array([ax0[0], 0.0, ax0[2]]) / np.linalg.norm(ax0[[0, 2]])
    boom_v = boom_mask(W, gc_, dh)
    wide_v = boom_mask(W, gc_, dh, along=(-0.75, BOOM_ALONG[1]))  # (its shaft: long triangles from the root, as in cform)

    def boom_tris(ix):
        span = np.ptp((W[ix] - gc_) @ dh, axis=1)
        return (boom_v[ix].all(axis=1) | (wide_v[ix].all(axis=1) & (span > 0.5))) & ~gun_v[ix].all(axis=1)

    allidx = np.frombuffer(g, "<u2", ib_n, ip + 2 * ib_off).reshape(-1, 3).astype(np.int64)
    boom_hit = boom_tris(allidx)
    boom_top = boom_tris(top) & ~keep
    print(f"  the nose boom: {int(boom_top.sum())} triangles at the top level, {int(boom_hit.sum())} in the range")
    hit = gun_v[allidx].all(axis=1) | boom_hit
    new = allidx.copy()
    new[hit] = new[hit][:, :1]
    out = bytearray(g)
    out[ip + 2 * ib_off:ip + 2 * (ib_off + ib_n)] = new.astype("<u2").tobytes()
    chk = np.frombuffer(out, "<u2", lv[1] * 3, ip + 2 * (ib_off + lv[0])).reshape(-1, 3).astype(np.int64)
    alive = (chk[:, 0] != chk[:, 1]) | (chk[:, 1] != chk[:, 2])
    gone = keep | boom_top
    assert not alive[gone].any() and (chk[~gone] == top[~gone]).all(), "patch check failed"
    assert out[:ip + 2 * ib_off] == g[:ip + 2 * ib_off] and out[ip + 2 * (ib_off + ib_n):] == g[ip + 2 * (ib_off + ib_n):]
    GEOM_OUT.parent.mkdir(parents=True, exist_ok=True)
    GEOM_OUT.write_bytes(bytes(out))
    print(f"wrote {GEOM_OUT}: {int(hit.sum())} of {len(allidx)} triangles of the range collapsed "
          f"(top level: {int(keep.sum())} gun + {int(boom_top.sum())} boom gone, {int(alive.sum())} left)")

    # ---- the gun's own mesh in world space (X-Ray matrices: row vectors, the translation in the last row)
    used = np.unique(top[keep])
    remap = -np.ones(vb_n, np.int64)
    remap[used] = np.arange(len(used))
    tris = remap[top[keep]]
    R, t = xf[:3, :3], xf[3, :3]
    sc = np.linalg.norm(R, axis=1)
    if np.abs(sc - 1).max() > 1e-3:
        sys.exit(f"the wreck's xform is scaled {sc}")
    Pw = pos[used] @ R + t
    Nw, Tw, Bw = nrm[used] @ R, tan[used] @ R, bin_[used] @ R
    UV = uv[used]
    # the bore: the mesh's long axis, pointing to the barrels (in the model's local space they lie further along -z)
    q = Pw - Pw.mean(0)
    axis = np.linalg.svd(q, full_matrices=False)[2][0]
    front = pos[used][:, 2] < pos[used][:, 2].mean()
    if np.dot(Pw[front].mean(0) - Pw[~front].mean(0), axis) < 0:
        axis = -axis
    c = (Pw.min(0) + Pw.max(0)) / 2
    cut_cform(Pw, c, np.array([axis[0], 0.0, axis[2]]) / np.linalg.norm(axis[[0, 2]]))
    print(f"gun in the world: box {Pw.min(0).round(3)} .. {Pw.max(0).round(3)}, centre {c.round(3)}, "
          f"muzzle direction {axis.round(3)}")

    # the prop: the gun as it sits on the wreck, the origin at its centre - spawn it at c with zero angles
    MESH_OUT.mkdir(parents=True, exist_ok=True)
    (MESH_OUT / "yakb_prop.ogf").write_bytes(rigid_ogf(Pw - c, Nw, Tw, Bw, UV, tris, texture, MASS))
    # the weapon: the muzzle along +z, y up (X-Ray's frame: x = y cross z)
    z = axis
    x = np.cross([0.0, 1.0, 0.0], z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    M = np.stack([x, y, z])  # rows: the weapon's axes in world space
    Pl = (Pw - c) @ M.T
    along = Pl[:, 2]
    back, tip = along.min(), along.max()
    grip = np.array([(Pl[:, 0].min() + Pl[:, 0].max()) / 2, (Pl[:, 1].min() + Pl[:, 1].max()) / 2 - GRIP_DROP,
                     back + GRIP * (tip - back)])
    Pl -= grip
    (MESH_OUT / "wpn_yakb.ogf").write_bytes(rigid_ogf(Pl, Nw @ M.T, Tw @ M.T, Bw @ M.T, UV, tris, texture, MASS))
    lo, hi = Pl.min(0), Pl.max(0)
    print(f"wrote yakb_prop.ogf and wpn_yakb.ogf ({len(used)} verts, {len(tris)} tris, texture {texture})")
    print(f"  weapon model: box {lo.round(3)} .. {hi.round(3)} (length {hi[2] - lo[2]:.2f} m)")
    print(f"  ltx: fire_point = 0, {(lo[1] + hi[1]) / 2:.3f}, {hi[2]:.3f}   shell_point = 0, {(lo[1] + hi[1]) / 2:.3f}, "
          f"{lo[2] + 0.25 * (hi[2] - lo[2]):.3f}")
    print(f"  prop spawn point: {c[0]:.3f}, {c[1]:.3f}, {c[2]:.3f}")
    hw = c + grip @ M  # the weapon's origin (the hand) where the gun lies on the wreck
    print(f"  on the wreck (pm_t800 YAKB_*): hand {hw[0]:.3f}, {hw[1]:.3f}, {hw[2]:.3f}  z {z[0]:.4f}, {z[1]:.4f}, "
          f"{z[2]:.4f}  y {y[0]:.4f}, {y[1]:.4f}, {y[2]:.4f}")

    if args.views:
        from PIL import Image, ImageDraw

        def draw(P, T, au, av, name, S=700, sel=None):
            lo_, hi_ = P[np.unique(T)].min(0), P[np.unique(T)].max(0)
            span = max(hi_[au] - lo_[au], hi_[av] - lo_[av]) or 1
            img = Image.new("RGB", (S, S), (25, 25, 25))
            d = ImageDraw.Draw(img)
            for k, tt in enumerate(T):
                q = [((P[i][au] - lo_[au]) / span * (S - 40) + 20, S - 20 - (P[i][av] - lo_[av]) / span * (S - 40))
                     for i in tt]
                d.polygon(q, outline=(255, 80, 60) if sel is not None and sel[k] else (170, 170, 170))
            d.text((8, 8), name, fill=(255, 200, 0))
            return img

        nose = ((pos[:, 2] < -5.8) & (pos[:, 1] < 1.0) & (np.abs(pos[:, 0]) < 1.2))[top].all(axis=1)
        ims = [draw(pos, top[nose], 2, 1, "wreck nose, side (local z/y): red = removed", sel=keep[nose]),
               draw(pos, chk[nose & alive], 2, 1, "after the patch"),
               draw(Pl, tris, 2, 1, "wpn_yakb side (z muzzle, y up), origin = hand"),
               draw(Pl, tris, 0, 1, "wpn_yakb front (x, y)")]
        W = Image.new("RGB", (1400, 1400))
        for i, im in enumerate(ims):
            W.paste(im, ((i % 2) * 700, (i // 2) * 700))
        p = ROOT / "_gen" / "heli_gun_views.png"
        W.save(p)
        print("views:", p)


if __name__ == "__main__":
    main()

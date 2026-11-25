"""The T-800's metal skull in place of a character's face: a stock character .ogf with its face mesh taken out and the
skull (and its eyes) put on its head bone. The skeleton, the animations and the hood/suit mesh stay the game's own, so
the model walks, holds weapons and wears what it wore.

  E:\\blender\\blender.exe -b -P tools/t800_export.py -- "<T-800.fbx>" _gen/t800/t800.npz      (once: the skull out)
  python tools/t800_head.py <src.ogf> <out.ogf> [--gamedata DIR]                           (numpy, Pillow)
  python tools/t800_head.py <hero dir> <out dir>       every .ogf in it (the actor's suits: actors\\hero\\*.ogf)
  in:  character visuals unpacked from the game (tools/xrdb_unpack.py --only meshes\\actors\\...),
       _gen/t800/t800.npz and the model's textures (head.png, eye.png, eye_I.png)
  out: the .ogf + textures/portal_mod/t800_head.dds, t800_eye.dds, t800_lens.dds in the gamedata it is written into
       (never committed: the T-800 model is Sketchfab "Terminator T-800 [SFM]" by rendysix, CC-BY)

Per kind of head (the model's children decide):
  face       a child textured act\\act_*face* or act_head_mask (the face and neck, or the soldier's balaclava): taken
             out, the skull and its eyes in. The skull is fitted to the model's eye bones (bind pose from S_IKDATA): its
             eyeballs on them, scaled by the eyes' distance; rigid on bip01_head (FVF_1L), its neck on bip01_neck
  glass      a sealed helmet with a visor (models\\antigas_glass or act_stalker_nauch_glass): the glass shows nothing
             through (a skull inside was not seen in game), so done as "eyes": the glowing eyes on the glass
  mask       the gas mask's lenses (their own models\\artefact2 child, or the mask's triangles inside those lenses' UVs,
             read from the commander's mask) retextured plain red under models\\selflight
  eyepieces  anything else with a small flat glass right in front of each eye (the exoskeleton's mask, all one mesh):
             that glass split off and glowing red whole, like the gas mask lenses
  eyes       anything else: the glowing eyes alone, pushed out onto the helmet's front
The eyes get models\\selflight.
"""
import argparse
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from ogf_dump import chunks, cstr  # noqa: E402
from p2_gun_ogf import set_hpb, chunk, sz  # noqa: E402

NPZ = ROOT / "_gen" / "t800" / "t800.npz"
TEX_SRC = Path(r"E:\видео\stalker_kick\model\textures")
VF_1L, VF_2L = 0x12071980, 0x240E3300
MT_SKELETON_GEOMDEF_ST = 5
SKULL = ("mesh3", "mesh4")      # the head and the jaw/teeth (texture head.png)
EYES = ("mesh5",)               # the eyeballs (eye.png, red)
TEX_HEAD, TEX_EYE, TEX_LENS = "portal_mod\\t800_head", "portal_mod\\t800_eye", "portal_mod\\t800_lens"
SHADER_HEAD, SHADER_EYE = "models\\model", "models\\selflight"
BACK = 0.004                    # m the skull sits back from the eye bones (the eyeballs' centres are behind the lids)
CUT = 0.15                      # m under the head bone: the skull's neck cut off there (inside the collar)
NECK = 0.03                     # m under the head bone: below it the skull's vertices follow bip01_neck
PROUD = 0.003                   # m the eyes stand out of a helmet's front (eyes-only heads)
LENS_REF = ROOT / "_gen" / "ogf_src" / "meshes" / "actors" / "hero" / "stalker_commander.ogf"  # lenses: own child
GAME_TEX = ROOT / "_gen" / "tex_src" / "textures"   # textures unpacked from the game (tools/xrdb_unpack.py)
TEX_EYEPIECE = "portal_mod\\t800_exo_lens"
# eyepiece glass traced by hand in the helmet's texture (UV, v down): the exoskeleton's mask (both eyes map to one)
GLASS_POLY = {"act\\act_st_exoskeleton_tank": [
    (0.8405, 0.5143), (0.8486, 0.4915), (0.8649, 0.4769), (0.8877, 0.4704), (0.9137, 0.4688), (0.9365, 0.4736),
    (0.9528, 0.4850), (0.9609, 0.5013), (0.9593, 0.5241), (0.9495, 0.5469), (0.9300, 0.5664), (0.9072, 0.5762),
    (0.8844, 0.5745), (0.8617, 0.5648), (0.8454, 0.5469), (0.8389, 0.5306)]}
V2L = np.dtype([("m", "<2u2"), ("p", "<3f4"), ("n", "<3f4"), ("t", "<3f4"), ("b", "<3f4"), ("w", "<f4"), ("uv", "<2f4")])
V1L = np.dtype([("p", "<3f4"), ("n", "<3f4"), ("t", "<3f4"), ("b", "<3f4"), ("uv", "<2f4"), ("m", "<u4")])


def bones_and_bind(b):
    """Bone names, parents and the bind pose in model space (4x4, column vectors) from S_BONE_NAMES and S_IKDATA."""
    names, parents, ik = [], [], None
    for cid, data in chunks(b):
        if cid == 13:
            n = struct.unpack_from("<I", data, 0)[0]
            i = 4
            for _ in range(n):
                nm, i = cstr(data, i)
                pa, i = cstr(data, i)
                i += 60
                names.append(nm)
                parents.append(pa)
        elif cid == 16:
            ik = data
    local = []
    i = 0
    for _ in names:
        i += 4
        _, i = cstr(ik, i)
        i += 4 + 60 + 16 + 32            # SBoneShape
        i += 4 + 48 + 4 + 4 + 4 + 12     # SJointIKData (with friction)
        rot = struct.unpack_from("<3f", ik, i)
        pos = struct.unpack_from("<3f", ik, i + 12)
        i += 24 + 16
        rows = set_hpb(-rot[1], -rot[0], -rot[2])   # setXYZi
        m = np.eye(4)
        m[:3, :3] = rows.T                          # columns = the bone's axes in its parent
        m[:3, 3] = pos
        local.append(m)
    world = []
    for k, nm in enumerate(names):
        p = parents[k]
        world.append(local[k] if not p else world[names.index(p)] @ local[k])
    return names, parents, world


FZ = 1.0  # the stock model's facing along z (set from its bones: the eyes in front of the head bone)


def t800_to_xray(P):
    """The FBX as imported: up -Y, facing +X, its left +Z  ->  X-Ray model space: up +Y, facing FZ * z; the sides are
    checked against the eye bones afterwards (mirrored if they came out swapped)."""
    return np.stack([P[:, 2], -P[:, 1], FZ * P[:, 0]], axis=1)


def tangents(P, N, UV, T):
    """Per-vertex tangent and binormal from the UVs (X-Ray's T and B), orthogonal to N."""
    tan = np.zeros_like(P)
    bit = np.zeros_like(P)
    p0, p1, p2 = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    u0, u1, u2 = UV[T[:, 0]], UV[T[:, 1]], UV[T[:, 2]]
    e1, e2 = p1 - p0, p2 - p0
    d1, d2 = u1 - u0, u2 - u0
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    r = np.where(np.abs(r) < 1e-12, 1e-12, r)
    sdir = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / r[:, None]
    tdir = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / r[:, None]
    for k in range(3):
        np.add.at(tan, T[:, k], sdir)
        np.add.at(bit, T[:, k], tdir)
    tan = tan - N * (tan * N).sum(1, keepdims=True)
    tan /= np.maximum(np.linalg.norm(tan, axis=1, keepdims=True), 1e-9)
    b = np.cross(N, tan)
    b *= np.sign((b * bit).sum(1, keepdims=True) + 1e-12)
    return tan, b


def load_parts(names):
    z = np.load(NPZ)
    Ps, Ns, UVs, Ts = [], [], [], []
    base = 0
    for nm in names:
        P = z[nm + "/P"]
        T = z[nm + "/T"]
        UV = z[nm + "/UV"]
        N = z[nm + "/N"]
        # corner data (per triangle corner) -> split vertices: one per corner keeps the UV seams and hard normals
        Pc = P[T.reshape(-1)]
        Ps.append(Pc)
        Ns.append(N.reshape(-1, 3))
        UVs.append(UV.reshape(-1, 2))
        Ts.append(np.arange(len(Pc)).reshape(-1, 3) + base)
        base += len(Pc)
    P, N, UV, T = np.concatenate(Ps), np.concatenate(Ns), np.concatenate(UVs), np.concatenate(Ts)
    # weld identical corners (same position, normal, uv)
    key = np.round(np.concatenate([P * 1e5, N * 1e3, UV * 1e5], axis=1)).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return P[first], N[first], UV[first], inv.reshape(-1)[T]


def child(P, N, UV, T, bone, tex, shader):
    Tn, Bn = tangents(P, N, UV, T)
    lo, hi = P.min(0), P.max(0)
    c = (lo + hi) / 2
    r = float(np.linalg.norm(P - c, axis=1).max())
    hdr = struct.pack("<BBH10f", 4, MT_SKELETON_GEOMDEF_ST, 0, *lo, *hi, *c, r)
    v = np.zeros(len(P), dtype=V1L)
    v["p"], v["n"], v["t"], v["b"] = P, N, Tn, Bn
    v["uv"] = np.stack([UV[:, 0], 1 - UV[:, 1]], axis=1)      # Blender v up -> D3D v down
    v["m"] = bone
    assert len(P) < 65536, "too many vertices for 16-bit indices"
    out = chunk(1, hdr) + chunk(2, sz(tex) + sz(shader))
    out += chunk(3, struct.pack("<II", VF_1L, len(P)) + v.tobytes())
    out += chunk(4, struct.pack("<I", T.size) + T.astype("<u2").tobytes())
    return out


def write_dds(img, path, size):
    """A8R8G8B8 with its mip chain (models alias without one)."""
    img = img.convert("RGBA").resize((size, size), Image.LANCZOS)
    levels = []
    s = size
    while s >= 1:
        lv = img.resize((s, s), Image.LANCZOS) if s != size else img
        r, g, b, a = lv.split()
        levels.append(Image.merge("RGBA", (b, g, r, a)).tobytes())
        s //= 2
    pf = struct.pack("<II4sIIIII", 32, 0x41, b"\0\0\0\0", 32, 0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000)
    hdr = struct.pack("<IIIIIII", 124, 0x2100F, size, size, size * 4, 0, len(levels)) + b"\0" * 44 + pf
    hdr += struct.pack("<IIIII", 0x401008, 0, 0, 0, 0)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"DDS " + hdr + b"".join(levels))


def textures(gamedata):
    tx = gamedata / "textures" / "portal_mod"
    head = Image.open(TEX_SRC / "head.png").convert("RGBA")
    head.putalpha(255)
    write_dds(head, tx / "t800_head.dds", 1024)
    eye = Image.open(TEX_SRC / "eye.png").convert("RGBA")
    # the red pupil (selflight lights by the texture): the eye texture's red disc, the rest of the ball darkened
    e = np.asarray(eye).astype(np.float32)
    red = (e[..., 0] > 150) & (e[..., 1] < 80) & (e[..., 2] < 80)
    e[..., :3] *= 0.35
    e[red, 0], e[red, 1], e[red, 2] = 255, 20, 10
    e[..., 3] = 255
    write_dds(Image.fromarray(e.astype(np.uint8)), tx / "t800_eye.dds", 256)
    # gas mask lenses: plain red, a little brighter in the middle (their UVs are the mask texture's, so no detail)
    yy, xx = np.mgrid[0:64, 0:64] / 63.0
    r = np.clip(1 - 0.35 * np.hypot(xx - 0.5, yy - 0.5) * 2, 0, 1)
    lens = np.stack([255 * r, 28 * r, 18 * r, np.full_like(r, 255)], axis=-1)
    write_dds(Image.fromarray(lens.astype(np.uint8)), tx / "t800_lens.dds", 64)
    # the exoskeleton's eyepieces: its own texture, the glass red (its highlights kept), the rest dimmed (selflight
    # shows the texture as it is, unlit)
    tex = "act\\act_st_exoskeleton_tank"
    src = GAME_TEX / (tex.replace("\\", "/") + ".dds")
    if src.exists():
        im = Image.open(src).convert("RGB")
        W, H = im.size
        a = np.asarray(glass_image(tex, W, H).filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32)[..., None] / 255
        c = np.asarray(im).astype(np.float32)
        lum = c.mean(2, keepdims=True) / 255
        red = np.clip(np.array([255, 36, 22]) * (0.8 + 1.2 * (lum - 0.2)), 0, 255)
        out = np.concatenate([c * 0.45 * (1 - a) + red * a, np.full((H, W, 1), 255)], axis=2)
        write_dds(Image.fromarray(out.astype(np.uint8)), tx / "t800_exo_lens.dds", W)


def glass_image(tex, W, H):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon([(u * W, v * H) for u, v in GLASS_POLY[tex]], fill=255)
    return m


def read_child(sub):
    """A child's chunks in order, with its texture, shader and vertices (a numpy record array, 1L or 2L)."""
    ch = list(chunks(sub))
    tex = shader = ""
    v = None
    for cid, d in ch:
        if cid == 2:
            tex, i = cstr(d, 0)
            shader, _ = cstr(d, i)
        elif cid == 3:
            fmt, n = struct.unpack_from("<II", d, 0)
            if fmt in (VF_1L, VF_2L):
                dt = V1L if fmt == VF_1L else V2L
                v = np.frombuffer(d[8:8 + n * dt.itemsize], dtype=dt)
    return {"chunks": ch, "tex": tex, "shader": shader, "v": v}


def top_tris(c):
    """The child's full-detail triangles: a progressive (PM) child's index buffer holds every LOD's sliding window;
    window 0 (SWIDATA: 4 reserved u32, count, then {i32 offset, u16 tris, u16 verts}) is the whole mesh."""
    d = dict(c["chunks"])
    idx = np.frombuffer(d[4][4:], "<u2")
    if 6 in d:
        off, nt, _ = struct.unpack_from("<iHH", d[6], 20)
        idx = idx[off:off + nt * 3]
    return idx.reshape(-1, 3)


def rechild(c, tris=None, tex=None, shader=None):
    """The child written again: as static (ST) with only `tris` if given (the LOD windows dropped), and/or with
    another texture and shader."""
    out = b""
    for cid, d in c["chunks"]:
        if cid == 1 and tris is not None:
            d = d[:1] + bytes([MT_SKELETON_GEOMDEF_ST]) + d[2:]
        elif cid == 2 and tex is not None:
            d = sz(tex) + sz(shader)
        elif cid == 4 and tris is not None:
            d = struct.pack("<I", tris.size) + tris.astype("<u2").tobytes()
        elif cid == 6 and tris is not None:
            continue
        out += chunk(cid, d)
    return out


def lens_ref_uv():
    """The commander's gas mask lens triangles in the mask texture's UV space."""
    for cid, data in chunks(LENS_REF.read_bytes()):
        if cid == 9:
            for _, sub in chunks(data):
                c = read_child(sub)
                if c["shader"].endswith("artefact2"):
                    return c["v"]["uv"][top_tris(c)]
    return None


def in_tris(pts, tri):
    """Which of `pts` (n,2) lie inside any of the 2D triangles `tri` (m,3,2)."""
    a, b, c = tri[:, 0][None], tri[:, 1][None], tri[:, 2][None]
    p = pts[:, None]
    v0, v1, v2 = c - a, b - a, p - a
    d00, d01, d11 = (v0 * v0).sum(-1), (v0 * v1).sum(-1), (v1 * v1).sum(-1)
    d02, d12 = (v0 * v2).sum(-1), (v1 * v2).sum(-1)
    den = d00 * d11 - d01 * d01
    den = np.where(np.abs(den) < 1e-12, 1e-12, den)
    u = (d11 * d02 - d01 * d12) / den
    w = (d00 * d12 - d01 * d02) / den
    return ((u >= -1e-4) & (w >= -1e-4) & (u + w <= 1 + 1e-4)).any(1)


def front_hit(kids, e, fz):
    """Where a ray from point e straight ahead (z * fz) leaves the model, against every child's full-detail triangles
    (bind pose, model space): (how far along the facing, child index, triangle index) of the front-most hit, or None."""
    best = None
    for ci, c in enumerate(kids):
        if c["v"] is None or 4 not in dict(c["chunks"]):
            continue
        tri = c["v"]["p"][top_tris(c)].astype(np.float64)          # (m,3,3)
        a, b, d = tri[:, 0], tri[:, 1], tri[:, 2]
        v0, v1 = d[:, :2] - a[:, :2], b[:, :2] - a[:, :2]
        v2 = e[None, :2] - a[:, :2]
        d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
        d02, d12 = (v0 * v2).sum(1), (v1 * v2).sum(1)
        den = d00 * d11 - d01 * d01
        ok = np.abs(den) > 1e-14
        den = np.where(ok, den, 1)
        u = (d11 * d02 - d01 * d12) / den      # weight of d
        w = (d00 * d12 - d01 * d02) / den      # weight of b
        hit = ok & (u >= 0) & (w >= 0) & (u + w <= 1)
        if hit.any():
            zz = (a[hit, 2] * (1 - u[hit] - w[hit]) + d[hit, 2] * u[hit] + b[hit, 2] * w[hit]) * fz
            k = int(zz.argmax())
            if best is None or zz[k] > best[0]:
                best = (float(zz[k]), ci, int(np.where(hit)[0][k]))
    return best


def eyepiece(c, t0, e, fz):
    """The helmet's eyepiece glass in front of eye e: the triangles joined (by shared vertices) to the front-most
    triangle the eye looks through, if they make a small flat piece around the eye's line; else None."""
    T = top_tris(c)
    seen, todo = {t0}, [t0]
    by_vert = {}
    for i, tt in enumerate(T):
        for v in tt:
            by_vert.setdefault(int(v), []).append(i)
    while todo and len(seen) <= 300:
        for v in T[todo.pop()]:
            for n in by_vert[int(v)]:
                if n not in seen:
                    seen.add(n)
                    todo.append(n)
    piece = np.zeros(len(T), bool)
    piece[list(seen)] = True
    p = c["v"]["p"][T[piece]].reshape(-1, 3)
    lo, hi = p.min(0), p.max(0)
    flat = (hi[2] - lo[2]) < 0.02 and (hi[:2] - lo[:2]).max() < 0.09
    around = (lo[:2] - 0.005 <= e[:2]).all() and (e[:2] <= hi[:2] + 0.005).all()
    return piece if piece.sum() <= 300 and flat and around else None


def head_kind(kids):
    kind = "eyes"
    for c in kids:
        t, sh = c["tex"].lower(), c["shader"].lower()
        if "face" in t or "head_mask" in t:
            return "face"
        if "antigas_glass" in sh or "nauch_glass" in t:
            kind = "glass"
        elif "antigas" in t and kind == "eyes":
            kind = "mask"
    return kind


def with_children(b, kids_bytes):
    return b"".join(chunk(cid, b"".join(chunk(k, s_) for k, s_ in enumerate(kids_bytes)) if cid == 9 else d)
                    for cid, d in chunks(b))


def build(b):
    """The model with the T-800 head: (bytes, a line on what was done)."""
    global FZ
    names, parents, bind = bones_and_bind(b)
    head = names.index("bip01_head")
    el, er = bind[names.index("eye_left")][:3, 3], bind[names.index("eye_right")][:3, 3]
    hp = bind[head][:3, 3]
    FZ = 1.0 if (el + er)[2] / 2 > hp[2] else -1.0
    raw = [sub for cid, data in chunks(b) if cid == 9 for _, sub in chunks(data)]
    kids = [read_child(sub) for sub in raw]
    kind = head_kind(kids)
    notes = []
    glass = kind == "glass"
    if glass:
        kind, notes = "eyes", ["glass"]
    if kind == "eyes" and not glass:
        # a helmet with eyepieces (the exoskeleton's mask): the eyepiece glass itself glows, whole (eyeballs behind it
        # sit off its centre and look cross-eyed)
        pieces, found = {}, 0
        for e in (el, er):
            h = front_hit(kids, e, FZ)
            pc = eyepiece(kids[h[1]], h[2], e, FZ) if h else None
            if pc is not None:
                found += 1
                pieces[h[1]] = pieces[h[1]] | pc if h[1] in pieces else pc
        if found == 2:
            out_kids = []
            for ci, (c, sub) in enumerate(zip(kids, raw)):
                if ci in pieces:
                    T, m = top_tris(c), pieces[ci]
                    tex = TEX_LENS
                    if c["tex"] in GLASS_POLY and (GAME_TEX / (c["tex"].replace("\\", "/") + ".dds")).exists():
                        # the glass traced in the texture: of the eyepiece, only the triangles over it glow (with the
                        # helmet's own texture, reddened there), its rubber rim stays lit as it was
                        g = np.asarray(glass_image(c["tex"], 1024, 1024)) > 0
                        uv = c["v"]["uv"][T]
                        pts = np.concatenate([uv, uv.mean(1, keepdims=True)], axis=1)
                        px = np.clip((pts * 1024).astype(int), 0, 1023)
                        m = m & g[px[..., 1], px[..., 0]].any(1)
                        tex = TEX_EYEPIECE
                    out_kids.append(rechild(c, tris=T[~m]))
                    out_kids.append(rechild(c, tris=T[m], tex=tex, shader=SHADER_EYE))
                    notes.append("%d of %d triangles split off as eyepieces (%s)" % (m.sum(), len(T), tex))
                else:
                    out_kids.append(sub)
            return with_children(b, out_kids), "eyepieces: " + ", ".join(notes)

    if kind == "mask":
        own = any(c["shader"].endswith("artefact2") for c in kids)
        ref = None if own else lens_ref_uv()
        out_kids = []
        for c, sub in zip(kids, raw):
            if c["shader"].endswith("artefact2"):
                out_kids.append(rechild(c, tex=TEX_LENS, shader=SHADER_EYE))
                notes.append("lens child retextured")
            elif "antigas" in c["tex"].lower() and ref is not None:
                T = top_tris(c)
                lens = in_tris(c["v"]["uv"][T].mean(1), ref)
                out_kids.append(rechild(c, tris=T[~lens]))
                out_kids.append(rechild(c, tris=T[lens], tex=TEX_LENS, shader=SHADER_EYE))
                notes.append("%d of %d mask triangles split off as lenses" % (lens.sum(), len(T)))
            else:
                out_kids.append(sub)
        return with_children(b, out_kids), "mask: " + ", ".join(notes)

    z = np.load(NPZ)
    tl, tr = t800_to_xray(z["bone/Bip_Eyeball_L"][None])[0], t800_to_xray(z["bone/Bip_Eyeball_R"][None])[0]
    # the model's left eye must land on eye_left: if the sides came out swapped, mirror x
    flip = np.sign(tl[0] - tr[0]) != np.sign(el[0] - er[0])
    s = np.linalg.norm(el - er) / np.linalg.norm(tl - tr)
    mid_t, mid_s = (tl + tr) / 2, (el + er) / 2
    fwd = np.array([0, 0, FZ])

    def place(P):
        X = t800_to_xray(P)
        if flip:
            X[:, 0] *= -1
        return (X - mid_t) * s + mid_s - fwd * BACK

    def place_n(N):
        X = t800_to_xray(N)
        if flip:
            X[:, 0] *= -1
        return X / np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-9)

    parts = []
    groups = [(EYES, TEX_EYE, SHADER_EYE)] if kind == "eyes" else [(SKULL, TEX_HEAD, SHADER_HEAD), (EYES, TEX_EYE, SHADER_EYE)]
    for group, tex, shader in groups:
        P, N, UV, T = load_parts(group)
        P, N = place(P), place_n(N)
        bone = np.full(len(P), head, dtype=np.uint32)
        if group == SKULL:
            # the model's head mesh runs down its neck to the shoulders: cut below CUT under the head bone, and what is
            # left under the head bone rides the neck (rigid on the head it swung out of the collar)
            T = T[~(P[T][:, :, 1] < hp[1] - CUT).all(1)]
            used = np.unique(T)
            remap = np.full(len(P), -1)
            remap[used] = np.arange(len(used))
            P, N, UV, T = P[used], N[used], UV[used], remap[T]
            bone = np.where(P[:, 1] < hp[1] - NECK, names.index("bip01_neck"), head).astype(np.uint32)
        if kind == "eyes":
            # no face to swap and no visor to look through: each eye pushed out along the facing until it stands PROUD
            # of the helmet's front (where a ray straight ahead from the eye bone leaves the model)
            for e in (el, er):
                side = P[:, 0] * np.sign(e[0]) > 0
                h = front_hit(kids, e, FZ)
                if h is None:
                    notes.append("eye %+.3f: no surface ahead, left" % e[0])
                    continue
                push = h[0] + PROUD - float((P[side, 2] * FZ).max())
                P[side, 2] += FZ * push
                notes.append("eye %+.3f out %.3f m" % (e[0], push))
        # winding: the stock meshes wind so that (p1-p0)x(p2-p0) goes along the normal (their face: 98 % of triangles);
        # a reflection in the axis change flips it
        fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
        if float(np.mean(np.sign((fn * N[T[:, 0]]).sum(1)))) < 0:
            T = T[:, [0, 2, 1]]
        notes.append("%s %d tris" % (tex.split("\\")[-1], len(T)))
        parts.append(child(P, N, UV, T, bone, tex, shader))

    kept = []
    for c, sub in zip(kids, raw):
        t = c["tex"].lower()
        if kind == "face" and ("face" in t or "head_mask" in t):
            notes.append("out " + t)
            continue
        kept.append(sub)
    return with_children(b, kept + parts), kind + ": " + ", ".join(notes)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", help="an .ogf, or a folder of them")
    ap.add_argument("out", help="the .ogf, or a folder")
    ap.add_argument("--gamedata", default=str(ROOT / "_gen" / "gamedata"))
    a = ap.parse_args()
    src, out = Path(a.src), Path(a.out)
    jobs = [(f, out / f.name) for f in sorted(src.glob("*.ogf"))] if src.is_dir() else [(src, out)]
    for f, o in jobs:
        data, line = build(f.read_bytes())
        o.parent.mkdir(parents=True, exist_ok=True)
        o.write_bytes(data)
        print("%-28s %s" % (f.name, line))
    textures(Path(a.gamedata))
    print("wrote", len(jobs), "model(s) to", out)


if __name__ == "__main__":
    main()

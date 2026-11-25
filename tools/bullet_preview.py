r"""A look at the replay's bullets without the game: reads every _gen/gamedata/meshes/portal_mod/pm_bullet_*.ogf back
(its vertices, indices and texture name - so the writer is checked too) with its .dds, and draws them side by side at
one scale, lit, from the side and from three quarters ahead.

  python tools/bullet_preview.py [out.png]      (default _gen/pm_bullets_preview.png)
"""
import math
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
GEN = ROOT / "_gen" / "gamedata"
PX = 14.0  # pixels per mm


def chunks(data):
    o = 0
    while o + 8 <= len(data):
        cid, size = struct.unpack_from("<II", data, o)
        yield cid & 0x7FFFFFFF, data[o + 8:o + 8 + size]
        o += 8 + size


def read_ogf(path):
    top = dict(chunks(path.read_bytes()))
    child = dict(chunks(dict(chunks(top[9]))[0]))
    tex = child[2].split(b"\0")[0].decode()
    fvf, n = struct.unpack_from("<II", child[3])
    assert fvf == 0x12071980, hex(fvf)
    v = np.frombuffer(child[3], dtype=np.dtype([("p", "<3f4"), ("n", "<3f4"), ("t", "<3f4"), ("b", "<3f4"),
                                                ("uv", "<2f4"), ("bone", "<u4")]), count=n, offset=8)
    cnt = struct.unpack_from("<I", child[4])[0]
    idx = np.frombuffer(child[4], "<u2", count=cnt, offset=4).reshape(-1, 3).astype(np.int64)
    return v["p"].astype(float), v["n"].astype(float), v["uv"].astype(float), idx, tex


def read_dds(path):
    d = path.read_bytes()
    h, w = struct.unpack_from("<II", d, 12)
    a = np.frombuffer(d, np.uint8, count=w * h * 4, offset=128).reshape(h, w, 4).astype(float)
    return a[..., [2, 1, 0]], a[..., 3]


def render(P, N, UV, T, tex, view, size):
    """Orthographic, the bullet's axis turned by the view (yaw about y, then pitch); z-buffer; Lambert + Blinn."""
    col, gl = tex
    yaw, pitch = view
    # the bullet lies along +x on screen (tip to the right): model z -> screen x
    Rz = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)  # model (x,y,z) -> (z, y, -x)
    cy, sy = math.cos(yaw), math.sin(yaw)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    cp, sp = math.cos(pitch), math.sin(pitch)
    Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    M = Rx @ Ry @ Rz
    Q = (P * 1000) @ M.T
    Nn = N @ M.T
    W, H = size
    sx = W / 2 + Q[:, 0] * PX
    syv = H / 2 - Q[:, 1] * PX
    depth = Q[:, 2]  # +z toward the viewer
    img = np.zeros((H, W, 3))
    zb = np.full((H, W), -1e9)
    alpha = np.zeros((H, W))
    L = np.array([-0.4, 0.7, 0.6])
    L /= np.linalg.norm(L)
    Hh = L + np.array([0, 0, 1.0])
    Hh /= np.linalg.norm(Hh)
    th, tw = col.shape[:2]
    for a, b, c in T:
        xs, ys = np.array([sx[a], sx[b], sx[c]]), np.array([syv[a], syv[b], syv[c]])
        x0, x1 = int(max(math.floor(xs.min()), 0)), int(min(math.ceil(xs.max()), W - 1))
        y0, y1 = int(max(math.floor(ys.min()), 0)), int(min(math.ceil(ys.max()), H - 1))
        if x1 < x0 or y1 < y0:
            continue
        den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
        if abs(den) < 1e-9:
            continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        w0 = ((ys[1] - ys[2]) * (X - xs[2]) + (xs[2] - xs[1]) * (Y - ys[2])) / den
        w1 = ((ys[2] - ys[0]) * (X - xs[2]) + (xs[0] - xs[2]) * (Y - ys[2])) / den
        w2 = 1 - w0 - w1
        ins = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not ins.any():
            continue
        z = w0 * depth[a] + w1 * depth[b] + w2 * depth[c]
        sub = zb[y0:y1 + 1, x0:x1 + 1]
        m = ins & (z > sub)
        if not m.any():
            continue
        n = w0[..., None] * Nn[a] + w1[..., None] * Nn[b] + w2[..., None] * Nn[c]
        n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
        uv = w0[..., None] * UV[a] + w1[..., None] * UV[b] + w2[..., None] * UV[c]
        tu = np.clip((uv[..., 0] % 1.0) * tw, 0, tw - 1).astype(int)
        tv = np.clip(uv[..., 1] * th, 0, th - 1).astype(int)
        albedo = col[tv, tu] / 255.0
        g = gl[tv, tu] / 255.0
        lam = np.clip((n * L).sum(2), 0, 1)
        spec = np.clip((n * Hh).sum(2), 0, 1) ** (8 + 60 * g) * g * 0.9
        rim = (1 - np.clip(n[..., 2], 0, 1)) ** 3 * 0.15
        shade = albedo * (0.22 + 0.85 * lam)[..., None] + (spec + rim)[..., None]
        sub[m] = z[m]
        img[y0:y1 + 1, x0:x1 + 1][m] = shade[m]
        alpha[y0:y1 + 1, x0:x1 + 1][m] = 1
    return (img.clip(0, 1) ** (1 / 1.1) * 255).astype(np.uint8), alpha


def main(out):
    files = sorted((GEN / "meshes" / "portal_mod").glob("pm_bullet_*.ogf"), key=lambda p: p.stat().st_mtime)
    order = [f.stem[len("pm_bullet_"):] for f in files]
    try:
        sys.path.insert(0, str(ROOT / "tools"))
        import bullet_ogf
        order = [n for n in bullet_ogf.B if (GEN / "meshes" / "portal_mod" / f"pm_bullet_{n}.ogf").exists()]
        notes = {n: bullet_ogf.B[n]["note"] for n in order}
    except Exception:
        notes = {}
    tiles = []
    for name in order:
        P, N, UV, T, tex = read_ogf(GEN / "meshes" / "portal_mod" / f"pm_bullet_{name}.ogf")
        t = read_dds(GEN / "textures" / (tex + ".dds"))
        ln = (P[:, 2].max() - P[:, 2].min()) * 1000
        W = int(ln * PX * 1.1) + 40
        Hh = int(max((P[:, 0].max() - P[:, 0].min()) * 1000 * PX * 1.6, 60)) + 20
        side, a1 = render(P, N, UV, T, t, (0.0, 0.25), (W, Hh))
        tq, a2 = render(P, N, UV, T, t, (-0.75, 0.35), (W, Hh))
        tiles.append((name, notes.get(name, ""), side, tq))
    pad = 12
    width = max(s.shape[1] + q.shape[1] for _, _, s, q in tiles) + pad * 3 + 260
    height = sum(max(s.shape[0], 40) + pad for _, _, s, _ in tiles) + pad
    sheet = Image.new("RGB", (width, height), (34, 36, 40))
    dr = ImageDraw.Draw(sheet)
    y = pad
    for name, note, s, q in tiles:
        dr.text((pad, y + 4), name, fill=(240, 240, 240))
        dr.text((pad, y + 18), note, fill=(170, 170, 170))
        x = 260
        for im in (s, q):
            pil = Image.fromarray(im)
            mask = Image.fromarray(((im.sum(2) > 0) * 255).astype(np.uint8))
            sheet.paste(pil, (x, y), mask)
            x += im.shape[1] + pad
        y += max(s.shape[0], 40) + pad
    sheet.save(out)
    print(f"wrote {out} {sheet.size}")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "_gen" / "pm_bullets_preview.png")

r"""The bullets the replay's bullet camera follows, one for every kind of round the game fires: our own models built from
the real bullets' sizes and looks (no outside assets). Jacketed rifle and pistol bullets with their ogives, boat tails,
cannelures and the barrel's land engravings leaning with its twist (so the spin shows); painted tips and rings where
the real ones have them (5.56 SS109 green, tracer orange, armour-piercing black, B-32 black with a red ring); a
truncated-cone 9x18 PMM, an exposed steel core (9x18 PBP, 9x19 7N21), a .45 hollow point with a post, 00 buckshot, a
ribbed lead slug on its felt wad, a finned flechette.

  python tools/bullet_ogf.py [name ...]     (numpy, Pillow from the user's site packages)
  out: _gen/gamedata/meshes/portal_mod/pm_bullet_<name>.ogf, _gen/gamedata/textures/portal_mod/pm_bullet_<name>.dds,
       _gen/pm_bullets_textures.png (every texture, for a look)

Real size in metres, +z the tip, the origin at its middle (the replay places a bullet by its middle, half its length
behind the recorded head of the bullet). One bone (MT_SKELETON_RIGID, FVF_1L as the stock world items). Texture: u
round the bullet (the angle phi, counter-clockwise in x,y), v along it: the top rows (v < VI) are the inside of a hollow
point, then the outside from the tip (V0) to the base (V1), the bottom rows (v > VB) the base. Its alpha is the gloss.
The engravings lean +phi toward the tip (a right-hand twist): the replay turns the model by +2 pi * way / twist about its
z (Fmatrix::rotateZ), so the grooves follow the barrel's lands. Which ammo gets which bullet and the twist:
mod/gamedata/config/portal_mod/pm_replay.ltx, [pm_replay_bullets].
"""
import math
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from p2_gun_ogf import (OGF_HEADER, OGF_TEXTURE, OGF_VERTICES, OGF_INDICES, OGF_CHILDREN, OGF_S_BONE_NAMES,  # noqa: E402
                        OGF_S_IKDATA, MT_SKELETON_GEOMDEF_ST, chunk, sz, header)

GEN = ROOT / "_gen" / "gamedata"
SHADER = "models\\model"
MT_SKELETON_RIGID = 10
VF_1L = 0x12071980
VI, V0, V1, VB = 0.04, 0.05, 0.965, 0.975  # texture rows: inside | tip .. base | base disc

# colours (sRGB) and their gloss (alpha)
TOMBAC = (186, 116, 66)  # copper-zinc cladding of Soviet steel jackets
GILDING = (200, 112, 74)  # 95/5 gilding metal of NATO jackets, redder
LEAD = (100, 103, 109)
STEEL = (150, 153, 160)
FELT = (172, 156, 124)
BLACK = (26, 26, 28)
RED = (168, 34, 30)
GREEN = (46, 124, 64)
ORANGE = (214, 106, 34)

DEFAULT = dict(kind="spitzer", base=None, tail=0.5, can=None, meplat=0.3, cap=0.6, jacket=TOMBAC, gloss=175, tip=None,
               band=None, lands=4, twist=0.0, mass=5.0, seg=40, depth=0.0, post=None, skives=0)
B = {}


def bullet(name, note, **kw):
    b = dict(DEFAULT, **kw)
    b["name"], b["note"] = name, note
    b["R"] = b["D"] / 2
    if b["base"] is None:  # the base's diameter
        b["base"] = b["D"] - 0.3
    b["rb"] = b["base"] / 2
    B[name] = b


# rifle (L, D, base = the base's diameter, in mm; tail = boat tail length; cyl = where the ogive starts; can = cannelure from/to)
bullet("545", "5.45x39 7N6", L=25.5, D=5.62, base=4.48, tail=3.5, cyl=12.5, meplat=0.25, can=(8.6, 9.6), lands=4,
       twist=200, mass=3.4)
bullet("545ap", "5.45x39 armour-piercing", L=25.5, D=5.62, base=4.48, tail=3.5, cyl=12.5, meplat=0.25, can=(8.6, 9.6),
       tip=(BLACK, 4.2), lands=4, twist=200, mass=3.7)
bullet("556", "5.56x45 SS109", L=23.1, D=5.70, base=4.6, tail=2.4, cyl=11.4, meplat=0.3, can=(7.4, 8.3), jacket=GILDING,
       tip=(GREEN, 5.0), lands=6, twist=178, mass=4.0)
bullet("556ap", "5.56x45 M995", L=23.1, D=5.70, base=4.6, tail=2.4, cyl=11.4, meplat=0.3, can=(7.4, 8.3),
       jacket=GILDING, tip=(BLACK, 5.0), lands=6, twist=178, mass=3.4)
bullet("57", "5.7x28 ball", L=21.6, D=5.70, base=4.9, tail=1.6, cyl=8.8, meplat=0.2, jacket=GILDING, lands=6, twist=231,
       mass=2.0)
bullet("57ap", "5.7x28 armour-piercing", L=21.6, D=5.70, base=4.9, tail=1.6, cyl=8.8, meplat=0.2, jacket=GILDING,
       tip=(BLACK, 4.0), lands=6, twist=231, mass=2.0)
bullet("762x54", "7.62x54R 7N1 / 7N14", L=32.3, D=7.92, base=6.3, tail=4.2, cyl=17.5, meplat=0.35, can=(11.0, 12.1),
       lands=4, twist=240, mass=9.8)
bullet("762x54ap", "7.62x54R B-32", L=34.0, D=7.92, base=6.3, tail=4.2, cyl=18.0, meplat=0.35, can=(11.2, 12.3),
       tip=(BLACK, 6.5), band=(RED, 2.6), lands=4, twist=240, mass=10.4)
bullet("762x51", "7.62x51 M62 tracer (the M134)", L=28.6, D=7.82, base=6.3, tail=3.9, cyl=15.2, meplat=0.35,
       can=(9.6, 10.6), jacket=GILDING, tip=(ORANGE, 5.5), lands=4, twist=305, mass=9.5)
bullet("127", "12.7x108 B-32 (the Mi-24's YakB)", L=64.0, D=12.98, base=10.4, tail=7.5, cyl=31.0, meplat=0.6,
       can=(19.0, 21.5), tip=(BLACK, 11.0), band=(RED, 4.0), lands=8, twist=381, mass=48.0, seg=48)
bullet("9x39", "9x39 SP-5 / PAB-9", L=33.0, D=9.25, base=7.6, tail=3.8, cyl=17.5, meplat=0.9, can=(12.0, 13.2), lands=6,
       twist=210, mass=16.2)
bullet("9x39ap", "9x39 SP-6", L=33.0, D=9.25, base=7.6, tail=3.8, cyl=17.5, meplat=0.9, can=(12.0, 13.2),
       tip=(BLACK, 7.0), lands=6, twist=210, mass=16.0)
# pistol
bullet("9x18", "9x18 57-N-181S", L=11.1, D=9.27, tail=0.5, cyl=5.6, meplat=1.2, lands=4, twist=240, mass=6.1)
bullet("9x18pbp", "9x18 PBP (steel core)", L=11.8, D=9.27, tail=0.5, cyl=5.4, meplat=0.9, tip=(STEEL, 2.6), lands=4,
       twist=240, mass=5.6)
bullet("9x18pmm", "9x18 PMM (truncated cone)", kind="cone", L=11.6, D=9.27, tail=0.5, cyl=4.8, meplat=2.4, lands=4,
       twist=240, mass=5.7)
bullet("9x19", "9x19 ball", L=15.5, D=9.02, tail=0.5, cyl=7.6, meplat=1.4, jacket=GILDING, lands=6, twist=250, mass=8.0)
bullet("9x19ap", "9x19 7N21 (steel core)", L=15.6, D=9.02, tail=0.5, cyl=7.0, meplat=0.4, tip=(STEEL, 4.6), lands=6,
       twist=250, mass=5.2)
bullet("45", ".45 ACP ball", L=17.3, D=11.48, tail=0.6, cyl=8.0, meplat=2.8, jacket=GILDING, lands=6, twist=406,
       mass=14.9)
bullet("45hp", ".45 ACP hollow point with a post", kind="hollow", L=15.2, D=11.48, tail=0.6, cyl=8.0, meplat=4.4,
       depth=6.0, post=(1.0, 4.0), skives=6, jacket=GILDING, lands=6, twist=406, mass=14.9)
# shotgun
bullet("buck", "12x70 00 buckshot pellet", kind="ball", L=8.4, D=8.4, jacket=LEAD, gloss=70, lands=0, mass=3.5, seg=24)
bullet("slug", "12x76 ribbed slug on its felt wad", kind="slug", L=22.0, D=18.5, meplat=4.6, jacket=LEAD, gloss=80,
       lands=0, twist=1200, mass=32.0, seg=96)
bullet("dart", "12x76 flechette", kind="dart", L=46.0, D=4.0, jacket=STEEL, gloss=200, lands=0, mass=3.0, seg=16)
WAD = 6.0  # the slug's felt wad, mm from the base
RIBS, RIB_D, RIB_LEAN = 12, 0.9, 0.022  # the slug's ribs: count, groove depth (mm), lean (rad per mm)


def ogive(z0, R, z1, m, cap=0.6, n=18, flat=False):
    """Tangent ogive from the bearing surface (z0, R): flat, it ends at the tip z1 with radius m (the caller adds the
    flat nose); round, it meets a spherical cap at radius m tangentially and the cap ends on the axis at z1 (a round
    nose for a big m, a fine point for a small one)."""
    a = R - m
    if flat or m < 0.05:
        lo = z1 - z0
        rho = (lo * lo + a * a) / (2 * a)
        pts = [(z0 + lo * (k / n) ** 0.9, 0.0) for k in range(n + 1)]
        pts = [(z, math.sqrt(max(rho * rho - (z - z0) ** 2, 0.0)) - (rho - R)) for z, _ in pts]
        pts[-1] = (z1, m if m >= 0.05 else 0.0)
        return pts
    zo = z1 - m * 0.5
    for _ in range(60):  # the junction zo such that the cap ends at z1
        lo = zo - z0
        rho = (lo * lo + a * a) / (2 * a)
        k = m + rho - R  # the normal at the junction, toward the ogive's centre (z0, R - rho), meets the axis ...
        if k <= 1e-6:
            raise ValueError("meplat too big for the ogive")
        zc = zo + m / k * (z0 - zo)  # ... at the cap's centre
        rc = math.hypot(zo - zc, m)
        zo += (z1 - (zc + rc)) * 0.7
    pts = []
    for j in range(n + 1):
        x = lo * (j / n) ** 0.9
        pts.append((z0 + x, math.sqrt(max(rho * rho - x * x, 0.0)) - (rho - R)))
    pts[-1] = (zo, m)
    t0 = math.atan2(m, zo - zc)
    for j in range(1, 8):
        t = t0 * (1 - j / 7)
        pts.append((zc + rc * math.cos(t), rc * math.sin(t)))
    pts[-1] = (z1, 0.0)
    return pts


def sections(b):
    """The outline from the base's centre to the tip, (z, r) in mm, as sections smooth inside, hard between. A section:
    (points, uv mode 'out' / 'in' / 'base', radius modulation or None)."""
    L, R, base, tail, cyl, m = b["L"], b["R"], b["rb"], b["tail"], b.get("cyl", b["L"]), b["meplat"]
    k = b["kind"]
    if k == "ball":
        pts = [(R - R * math.cos(t), R * math.sin(t)) for t in np.linspace(0, math.pi, 17)]
        pts[0], pts[-1] = (0.0, 0.0), (L, 0.0)
        return [(pts, "out", None)]
    if k == "slug":
        r_wad, r_sb, body_end = R - 0.3, R - 0.9, 14.5

        def ribs(phi, z):
            g = np.clip((np.cos(RIBS * (phi - RIB_LEAN * z)) - 0.15) * 1.8, 0, 1)
            return RIB_D * g

        return [([(0.0, 0.0), (0.0, r_wad)], "base", None),
                ([(0.0, r_wad), (WAD, r_wad)], "out", None),
                ([(WAD, r_wad), (WAD, r_sb)], "out", None),
                ([(WAD, r_sb), (WAD + 1.2, R)], "out", None),
                ([(z, R) for z in np.linspace(WAD + 1.2, body_end, 28)], "out", ribs),
                (ogive(body_end, R, L, m, flat=True, n=10), "out", None),
                ([(L, m), (L, 0.0)], "out", None)]
    if k == "dart":
        nose = L - 9.0
        return [([(0.0, 0.0), (0.0, R)], "base", None),
                ([(0.0, R), (nose, R)], "out", None),
                ([(nose + 9.0 * t, R * (1 - t) ** 1.2 + 0.0) for t in np.linspace(0, 1, 8)], "out", None)]
    out = [([(0.0, 0.0), (0.0, base)], "base", None)]
    if tail > 0.8:
        out.append(([(0.0, base), (tail, R)], "out", None))
    else:  # a flat base with a small round edge
        out.append(([(0.0, base), (tail * 0.4, R - 0.03), (tail, R)], "out", None))
    can = b["can"]
    if can:
        cr = R - 0.17
        out += [([(tail, R), (can[0], R)], "out", None),
                ([(can[0], R), (can[0] + 0.2, cr), (can[1] - 0.2, cr), (can[1], R)], "out", None),
                ([(can[1], R), (cyl, R)], "out", None)]
    else:
        out.append(([(tail, R), (cyl, R)], "out", None))
    if k == "cone":
        out.append(([(cyl, R), (L - 0.25, m + 0.12), (L, m - 0.05)], "out", None))
        out.append(([(L, m - 0.05), (L, 0.0)], "out", None))
    elif k == "hollow":
        d = b["depth"]
        pr, ph = b["post"]
        out.append((ogive(cyl, R, L, m, flat=True), "out", None))
        out.append(([(L, m), (L - 0.15, m - 0.3), (L - 0.4, m - 0.5)], "in", None))  # the jacket's folded rim
        out.append(([(L - 0.4, m - 0.5), (L - d * 0.55, m - 1.6), (L - d, 1.9)], "in", None))  # the cavity's wall
        out.append(([(L - d, 1.9), (L - d, pr * 1.3)], "in", None))  # its floor
        out.append(([(L - d, pr * 1.3), (L - d + ph, pr), (L - d + ph + 0.3, pr * 0.6), (L - d + ph + 0.4, 0.0)],
                    "in", None))  # the post
    else:
        out.append((ogive(cyl, R, L, m, b["cap"]), "out", None))
    return out


def vrow(b, z, mode):
    L = b["L"]
    if mode == "base":
        return 0.5 * (VB + 1.0)
    if mode == "in":
        return 0.003 + (VI - 0.006) * min(max((L - z) / max(b["depth"], 1e-3), 0.0), 1.0)
    return V0 + (1.0 - z / L) * (V1 - V0)


def build_mesh(b):
    P, N, UV, T = [], [], [], []
    SEG = b["seg"]
    phis = 2 * math.pi * np.arange(SEG) / SEG
    for pts, mode, mod in sections(b):
        # the outline's own normal at each point (radial, axial), the average of its segments': it only orients
        # the mesh's normals and stands in where they degenerate (the axis)
        segn = []
        for (z0, r0), (z1, r1) in zip(pts, pts[1:]):
            dz, dr = z1 - z0, r1 - r0
            mm = math.hypot(dz, dr)
            segn.append((dz / mm, -dr / mm))
        pn = []
        for k in range(len(pts)):
            a, c = segn[max(k - 1, 0)], segn[min(k, len(segn) - 1)]
            nr, nz = a[0] + c[0], a[1] + c[1]
            mm = math.hypot(nr, nz) or 1.0
            pn.append((nr / mm, nz / mm))
        K = len(pts)
        G = np.zeros((K, SEG, 3))
        for k, (z, r) in enumerate(pts):
            rr = r - (mod(phis, z) if mod else 0.0)
            G[k, :, 0], G[k, :, 1], G[k, :, 2] = rr * np.cos(phis), rr * np.sin(phis), z
        # the mesh's normals from its grid: along the outline (one-sided at a section's ends: hard edges) x round it
        ta = np.zeros_like(G)
        ta[1:-1] = G[2:] - G[:-2]
        ta[0], ta[-1] = G[1] - G[0], G[-1] - G[-2]
        tr = np.roll(G, -1, 1) - np.roll(G, 1, 1)
        nn = np.cross(tr, ta)
        ln = np.linalg.norm(nn, axis=2, keepdims=True)
        ana = np.stack([np.outer([p[0] for p in pn], np.cos(phis)), np.outer([p[0] for p in pn], np.sin(phis)),
                        np.repeat([[p[1]] for p in pn], SEG, 1)], 2)
        nn = np.where(ln > 1e-9, nn / np.maximum(ln, 1e-12), ana)
        nn *= np.sign((nn * ana).sum(2, keepdims=True) + 1e-12)
        rows = []
        for k in range(K):
            row = []
            for s in range(SEG + 1):
                q = s % SEG
                P.append(G[k, q] / 1000.0)
                N.append(nn[k, q])
                UV.append((s / SEG, vrow(b, pts[k][0], mode)))
                row.append(len(P) - 1)
            rows.append(row)
        for a, c in zip(rows, rows[1:]):
            for s in range(SEG):
                T.append((a[s], c[s + 1], a[s + 1]))
                T.append((a[s], c[s], c[s + 1]))
    if b["kind"] == "dart":  # four fins: thin swept plates
        for f in range(4):
            phi = math.pi / 4 + f * math.pi / 2
            rad = np.array([math.cos(phi), math.sin(phi), 0.0])
            tan = np.array([-math.sin(phi), math.cos(phi), 0.0])
            ri, ro = b["R"] - 0.3, 5.6
            poly = [(ri, 0.0), (ro, 0.6), (ro, 7.0), (ri, 12.0)]  # (radius, z), the trailing edge at the base
            for side in (-1, 1):
                q = [rad * r + np.array([0, 0, z]) + tan * 0.25 * side for r, z in poly]
                n = tan * side
                idx = []
                for (r, z), p in zip(poly, q):
                    P.append(p / 1000.0)
                    N.append(n)
                    UV.append((phi / (2 * math.pi) + 0.02 * side, vrow(b, z, "out")))
                    idx.append(len(P) - 1)
                T.append((idx[0], idx[1], idx[2]))
                T.append((idx[0], idx[2], idx[3]))
            for e in range(4):  # the plate's edges
                (r0, z0), (r1, z1) = poly[e], poly[(e + 1) % 4]
                d = np.array([0, 0, z1 - z0]) + rad * (r1 - r0)
                n = np.cross(d, tan)
                n /= np.linalg.norm(n)
                mid = rad * (r0 + r1) / 2 + np.array([0, 0, (z0 + z1) / 2])
                cen = rad * (ri + ro) / 2 + np.array([0, 0, 5.0])
                if np.dot(n, mid - cen) < 0:
                    n = -n
                idx = []
                for (r, z) in ((r0, z0), (r1, z1)):
                    for side in (-1, 1):
                        P.append((rad * r + np.array([0, 0, z]) + tan * 0.25 * side) / 1000.0)
                        N.append(n)
                        UV.append((phi / (2 * math.pi), vrow(b, z, "out")))
                        idx.append(len(P) - 1)
                T.append((idx[0], idx[1], idx[3]))
                T.append((idx[0], idx[3], idx[2]))
    P, N, UV, T = np.array(P, float), np.array(N, float), np.array(UV, float), np.array(T, np.int64)
    P[:, 2] -= b["L"] / 2000.0  # the origin at the middle
    # drop the triangles a point on the axis makes flat, then wind every one the stock way: (p1-p0)x(p2-p0) along N
    e = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    T = T[np.linalg.norm(e, axis=1) > 1e-14]
    e = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    flip = (e * (N[T[:, 0]] + N[T[:, 1]] + N[T[:, 2]])).sum(1) < 0
    T[flip] = T[flip][:, [0, 2, 1]]
    return P, N, UV, T


def tangents(P, N, UV, T):
    tan = np.zeros_like(P)
    bit = np.zeros_like(P)
    e1, e2 = P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]
    d1, d2 = UV[T[:, 1]] - UV[T[:, 0]], UV[T[:, 2]] - UV[T[:, 0]]
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    r = np.where(np.abs(r) < 1e-12, 1e-12, r)
    sdir = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / r[:, None]
    tdir = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / r[:, None]
    for k in range(3):
        np.add.at(tan, T[:, k], sdir)
        np.add.at(bit, T[:, k], tdir)
    tan = tan - N * (tan * N).sum(1, keepdims=True)
    bad = np.linalg.norm(tan, axis=1) < 1e-9
    tan[bad] = np.cross(N[bad], [0.0, 0.0, 1.0]) + np.cross(N[bad], [1.0, 0.0, 0.0]) * 1e-3
    tan /= np.maximum(np.linalg.norm(tan, axis=1, keepdims=True), 1e-9)
    bn = np.cross(N, tan)
    bn *= np.sign((bn * bit).sum(1, keepdims=True) + 1e-12)
    return tan, bn


def blur(a, s):
    lo, hi = a.min(), a.max()
    if hi - lo < 1e-9:
        return a
    im = Image.fromarray(((a - lo) / (hi - lo) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(s))
    return np.asarray(im, float) / 255 * (hi - lo) + lo


def texture(b, w=256, h=256):
    """u round the bullet, v along it (see the module's doc). Alpha = gloss."""
    rng = np.random.default_rng(sum(map(ord, b["name"])) * 7919)
    L, tail, cyl = b["L"], b["tail"], b.get("cyl", b["L"])
    u = (np.arange(w) + 0.5) / w
    v = (np.arange(h) + 0.5) / h
    U, Vv = np.meshgrid(u, v)
    Z = (1.0 - (Vv - V0) / (V1 - V0)) * L
    out_rows = (Vv >= VI) & (Vv <= VB)
    img = np.ones((h, w, 3)) * np.array(b["jacket"], float)
    gloss = np.full((h, w), float(b["gloss"]))
    lead = b["jacket"] in (LEAD,)
    # lengthwise grain from drawing the jacket (or the lead's casting), and the polish toward the tip
    grain = blur(rng.normal(0, 1, (h, w)) * 0.3 + rng.normal(0, 1, (1, w)).repeat(h, 0), 1.0)
    img += grain[..., None] * (np.array([9, 9, 9]) if lead else np.array([7, 5, 3]))
    if not lead and b["kind"] not in ("dart",):
        img *= (0.92 + 0.12 * np.clip((Z - cyl) / max(L - cyl, 1e-3), 0, 1))[..., None]
    if b["can"]:
        c0, c1 = b["can"]
        can = out_rows & (Z > c0) & (Z < c1)
        img[can] *= 0.6
        gloss[can] = 110
        knurl = can & ((np.floor(U * 90) % 2) == 0)  # the rolled knurling
        img[knurl] *= 0.8
    if b["kind"] not in ("ball", "slug", "dart"):  # powder soot on the base and the tail
        soot = np.clip((tail + 1.0 - Z) / (tail + 1.0), 0, 1) * out_rows
        img *= (1 - 0.55 * soot)[..., None]
        gloss -= 120 * soot
    # the lands' engravings on the bearing surface, leaning with the twist (+phi toward the tip): the lands cut the
    # jacket bright and smooth, a thin dark lip at each side; they fade in and out at the bearing surface's ends
    if b["lands"] and b["twist"] > 0:
        fade = np.clip(np.minimum(Z - tail, cyl - Z) / 0.5, 0, 1) * out_rows
        n = b["lands"]
        wg = 0.15 / n  # half a land's width in turns
        bright = np.minimum(np.array(b["jacket"], float) * 1.22 + 14, 255)
        for k in range(n):
            c = (k / n + (Z - tail) / b["twist"]) % 1.0
            d = np.abs(((U - c) + 0.5) % 1.0 - 0.5)
            gw = np.clip((wg - d) / 0.006, 0, 1) * fade
            ew = np.clip(1 - np.abs(d - wg) / 0.005, 0, 1) * fade
            img = img * (1 - 0.55 * gw[..., None]) + bright * 0.55 * gw[..., None]
            gloss = gloss * (1 - gw) + 230 * gw
            img *= (1 - 0.3 * ew)[..., None]
    # painted tip and ring, the edge a little ragged and soft
    rag = blur(rng.normal(0, 1, (1, w)), 2.0).repeat(h, 0) * 0.25

    def paint(mask_w, col, gl, gn=3):
        mw = (mask_w * out_rows)[..., None]
        nonlocal img, gloss
        img = img * (1 - mw) + (np.array(col, float) + grain[..., None] * gn) * mw
        gloss = gloss * (1 - mw[..., 0]) + gl * mw[..., 0]

    if b["tip"]:
        col, ln = b["tip"]
        edge = L - ln - rag
        wt = np.clip((Z - edge) / 0.18 + 0.5, 0, 1)
        if col == STEEL:  # an exposed steel core: bright, turned; the jacket's end a dark ring
            paint(wt, STEEL, 215, 6)
            img *= (1 - 0.5 * np.clip(1 - np.abs(Z - edge) / 0.22, 0, 1) * out_rows)[..., None]
        else:
            paint(wt, col, 120)
        if b["band"]:
            bc, bl = b["band"]
            paint(np.clip((Z - (edge - bl)) / 0.18 + 0.5, 0, 1) * (1 - wt), bc, 120)
    if b["kind"] == "slug":
        wad = out_rows & (Z < WAD)
        fel = blur(rng.normal(0, 1, (h, w)), 0.7)
        img[wad] = np.array(FELT, float) + fel[wad][:, None] * 18
        gloss[wad] = 20
    if lead:  # dents and flats from the other pellets, the bore and the choke (the slug's only on its nose)
        for _ in range(18 if b["kind"] == "ball" else 5):
            lo_z = 15.5 if b["kind"] == "slug" else 0.1 * L
            cu, cz, r = rng.uniform(0, 1), rng.uniform(lo_z, 0.9 * L), rng.uniform(0.02, 0.05)
            dd = np.clip(1 - (((U - cu + 0.5) % 1.0 - 0.5) ** 2 + ((Z - cz) / L * 0.5) ** 2) / (r * r), 0, 1) ** 0.5
            dd *= out_rows
            img *= (1 - 0.14 * dd)[..., None]
            gloss = gloss * (1 - dd) + 130 * dd
    if b["skives"]:  # the hollow point's skives: cuts in the jacket from the rim down
        for k in range(b["skives"]):
            d = np.abs(((U - k / b["skives"]) + 0.5) % 1.0 - 0.5)
            cut = out_rows & (Z > L - 3.0) & (d < 0.006)
            img[cut] *= 0.35
    # scratches
    for _ in range(10):
        uu, z0 = rng.uniform(0, 1), rng.uniform(tail, L - 2)
        zz = out_rows & (Z > z0) & (Z < z0 + rng.uniform(0.6, 3.0)) & (np.abs(U - uu) < 0.003)
        img[zz] = img[zz] * 0.6 + 90
    # the inside of a hollow point: the jacket's rim, then the lead core and the post
    ins = Vv < VI
    if b["depth"]:
        depth_frac = (Vv - 0.003) / (VI - 0.006)
        rim = ins & (depth_frac < 0.06)
        img[ins] = np.array(LEAD, float) * 0.8 + grain[ins][:, None] * 8
        gloss[ins] = 60
        img[rim] = np.array(b["jacket"], float) * 1.05
        gloss[rim] = 200
    # the base
    bas = Vv > VB
    if b["kind"] == "slug":
        img[bas] = np.array(FELT, float) * 0.8
        gloss[bas] = 20
    elif b["kind"] == "dart":
        img[bas] = np.array(STEEL, float) * 0.7
        gloss[bas] = 150
    else:  # the jacket folded over the core, dulled by the powder (dark, but not a hole)
        img[bas] = np.array(b["jacket"], float) * 0.72 + grain[bas][:, None] * 4
        gloss[bas] = 70
    rgba = np.dstack([img.clip(0, 255), gloss.clip(0, 255)]).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def write_dds(img, path):
    """A8R8G8B8 with its mip chain (models alias without one)."""
    w, h = img.size
    levels = []
    lw, lh = w, h
    while True:
        lv = img.resize((lw, lh), Image.LANCZOS) if (lw, lh) != (w, h) else img
        r, g, bl, a = lv.split()
        levels.append(Image.merge("RGBA", (bl, g, r, a)).tobytes())
        if lw == 1 and lh == 1:
            break
        lw, lh = max(1, lw // 2), max(1, lh // 2)
    pf = struct.pack("<II4sIIIII", 32, 0x41, b"\0\0\0\0", 32, 0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000)
    hdr = struct.pack("<IIIIIII", 124, 0x2100F, h, w, w * 4, 0, len(levels)) + b"\0" * 44 + pf
    hdr += struct.pack("<IIIII", 0x401008, 0, 0, 0, 0)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"DDS " + hdr + b"".join(levels))


def write_ogf(b, P, N, UV, T, path, tex):
    Tn, Bn = tangents(P, N, UV, T)
    lo, hi = P.min(0), P.max(0)
    verts = bytearray(struct.pack("<II", VF_1L, len(P)))
    for k in range(len(P)):
        verts += struct.pack("<12f2fI", *P[k], *N[k], *Tn[k], *Bn[k], UV[k][0], UV[k][1], 0)
    assert len(P) < 65536
    idx = struct.pack("<I", T.size) + T.astype("<u2").tobytes()
    child = chunk(OGF_HEADER, header(MT_SKELETON_GEOMDEF_ST, P))
    child += chunk(OGF_TEXTURE, sz(tex) + sz(SHADER))
    child += chunk(OGF_VERTICES, bytes(verts)) + chunk(OGF_INDICES, idx)
    box = struct.pack("<9f3f3f", 1, 0, 0, 0, 1, 0, 0, 0, 1, *((lo + hi) / 2), *((hi - lo) / 2))
    bn = struct.pack("<I", 1) + sz("bullet") + sz("") + box
    ik = struct.pack("<I", 1) + sz("default_object")
    ik += struct.pack("<HH", 1, 0) + box + b"\0" * 16 + b"\0" * 32  # SBoneShape: box
    ik += struct.pack("<I", 0) + struct.pack("<12f", *([0, 0, 1, 1] * 3))  # SJointIKData: rigid
    ik += struct.pack("<2fI3f", 1, 1, 0, 0, 0, 0)
    ik += struct.pack("<3f3f", 0, 0, 0, 0, 0, 0)
    ik += struct.pack("<f3f", b["mass"] / 1000.0, *((lo + hi) / 2))
    ogf = chunk(OGF_HEADER, header(MT_SKELETON_RIGID, P))
    ogf += chunk(OGF_CHILDREN, chunk(0, child))
    ogf += chunk(OGF_S_BONE_NAMES, bn)
    ogf += chunk(OGF_S_IKDATA, ik)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(ogf)
    return lo, hi


def main(names):
    sheet = []
    for name in names or list(B):
        b = B[name]
        P, N, UV, T = build_mesh(b)
        tex = f"portal_mod\\pm_bullet_{name}"
        lo, hi = write_ogf(b, P, N, UV, T, GEN / "meshes" / "portal_mod" / f"pm_bullet_{name}.ogf", tex)
        img = texture(b)
        write_dds(img, GEN / "textures" / "portal_mod" / f"pm_bullet_{name}.dds")
        sheet.append((name, img))
        print(f"pm_bullet_{name:9s} {b['note']:36s} {len(P):5d} verts {len(T):5d} tris, "
              f"{(hi[2] - lo[2]) * 1000:5.1f} x {(hi[0] - lo[0]) * 1000:5.2f} mm")
    cols = 6
    rows = (len(sheet) + cols - 1) // cols
    out = Image.new("RGB", (cols * 266, rows * 280), (40, 40, 40))
    dr = ImageDraw.Draw(out)
    for k, (name, img) in enumerate(sheet):
        x, y = (k % cols) * 266 + 5, (k // cols) * 280 + 5
        out.paste(img.convert("RGB"), (x, y + 18))
        dr.text((x, y + 2), name, fill=(230, 230, 230))
    out.save(ROOT / "_gen" / "pm_bullets_textures.png")


if __name__ == "__main__":
    main(sys.argv[1:])

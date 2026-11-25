"""The drone's world model (pm_drone): a small quadcopter put together from the game's own meshes - no outside assets.
  python tools/drone_ogf.py [--check]        (numpy; the universal-modder venv's python has it)
  in:  _gen/ogf_src/meshes/... (tools/xrdb_unpack.py from the user's own game archives):
         equipments/item_datchik1.ogf       the body: a sensor box (and its lit panel on top)
         physics/decor/ventilator_mike.ogf  the propellers: the fan's five blades (child 1) and its hub (child 0), shrunk
         equipments/camera.ogf              the camera: the security camera's lens (child 1) under the nose
  out: _gen/gamedata/meshes/portal_mod/pm_drone.ogf  (never committed: made of the game's meshes)
The arms, the motors and the skids are boxes of our own, textured with a flat patch of the body's texture.
One bone (MT_SKELETON_RIGID, FVF_1L as the stock world items), origin at the body's middle, +z forward, +y up; the bone's
box shape is the mesh's bounds (the physics shell when it lies on the ground or is carried by level.portal_pose_object).
--check prints, for every source part, how many triangles wind the stock way ((p1-p0)x(p2-p0) along the normal).
"""
import struct
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from p2_gun_ogf import (OGF_HEADER, OGF_TEXTURE, OGF_VERTICES, OGF_INDICES, OGF_CHILDREN, OGF_S_BONE_NAMES,  # noqa: E402
                        OGF_S_IKDATA, MT_SKELETON_GEOMDEF_ST, chunk, sz, header)

SRC = ROOT / "_gen" / "ogf_src" / "meshes"
OUT = ROOT / "_gen" / "gamedata" / "meshes" / "portal_mod" / "pm_drone.ogf"
MT_SKELETON_RIGID = 10
VF_1L = 0x12071980
MASS = 1.2  # kg
ARM = 0.21  # m from the middle to each rotor's axis (along the diagonals)
ROTOR_Y = 0.055  # rotor plane above the body's middle
BODY_TEX = "item\\item_ustroystva"
FLAT_UV = (0.06, 0.94)  # a dark corner of the body's texture for our own boxes


def chunks(b):
    i = 0
    while i + 8 <= len(b):
        cid, size = struct.unpack_from("<II", b, i)
        yield cid & 0x7FFFFFFF, b[i + 8:i + 8 + size]
        i += 8 + size


def cstr(b, i):
    j = b.index(b"\0", i)
    return b[i:j].decode("cp1251"), j + 1


def read_children(path):
    """[(texture, shader, P, N, T, B, UV, tris)] of an OGF's children (FVF_1L; a progressive mesh's full-detail window)."""
    out = []
    for cid, data in chunks(path.read_bytes()):
        if cid != OGF_CHILDREN:
            continue
        for _, sub in chunks(data):
            c = dict(chunks(sub))
            tex, i = cstr(c[OGF_TEXTURE], 0)
            shd, _ = cstr(c[OGF_TEXTURE], i)
            fmt, n = struct.unpack_from("<II", c[OGF_VERTICES], 0)
            assert fmt == VF_1L, f"{path.name}: vertex format {fmt:#x}"
            a = np.frombuffer(c[OGF_VERTICES][8:8 + n * 60], dtype=np.dtype(
                [("p", "<3f4"), ("n", "<3f4"), ("t", "<3f4"), ("b", "<3f4"), ("uv", "<2f4"), ("m", "<u4")]))
            ni = struct.unpack_from("<I", c[OGF_INDICES], 0)[0]
            idx = np.frombuffer(c[OGF_INDICES][4:4 + ni * 2], dtype="<u2").astype(np.int64)
            if 6 in c:  # SWIDATA: u32 reserved[4], u32 count, then {s32 offset, u16 num_tris, u16 num_verts}; window 0 = full
                off, ntri, _ = struct.unpack_from("<iHH", c[6], 20)
                idx = idx[off:off + ntri * 3]
            out.append((tex, shd, a["p"].astype(np.float64), a["n"].astype(np.float64), a["t"].astype(np.float64),
                        a["b"].astype(np.float64), a["uv"].astype(np.float64), idx.reshape(-1, 3)))
    return out


def winding(P, N, tris):
    c = np.cross(P[tris[:, 1]] - P[tris[:, 0]], P[tris[:, 2]] - P[tris[:, 0]])
    return float(((c * N[tris].mean(1)).sum(1) > 0).mean())


def rot(axis, deg):
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    x, y, z = axis
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


class Mesh:
    """Parts grouped by (texture, shader) -> one child each."""

    def __init__(self):
        self.groups = {}

    def add(self, tex, shd, P, N, T, B, UV, tris):
        g = self.groups.setdefault((tex, shd), [[], [], [], [], [], [], 0])
        g[0].append(P), g[1].append(N), g[2].append(T), g[3].append(B), g[4].append(UV), g[5].append(tris + g[6])
        g[6] += len(P)

    def add_part(self, part, R=np.eye(3), s=1.0, t=(0, 0, 0), centre=None):
        tex, shd, P, N, T, B, UV, tris = part
        if centre is not None:
            P = P - centre
        P = (P * s) @ R.T + np.asarray(t, dtype=np.float64)
        self.add(tex, shd, P, N @ R.T, T @ R.T, B @ R.T, UV, tris)

    def add_box(self, lo, hi, R=np.eye(3), t=(0, 0, 0), tex=BODY_TEX, shd="models\\model", uv=FLAT_UV):
        """An axis-aligned box lo..hi (in its own frame), turned by R and moved by t; faces wound the stock way."""
        lo, hi = np.asarray(lo, float), np.asarray(hi, float)
        P, N, T, B, tris = [], [], [], [], []
        for axis in range(3):
            for sign in (-1, 1):
                n = np.zeros(3)
                n[axis] = sign
                u, v = np.zeros(3), np.zeros(3)
                u[(axis + 1) % 3], v[(axis + 2) % 3] = 1, 1
                corners = []
                for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    p = np.where(n > 0, hi, np.where(n < 0, lo, 0))
                    p = p + np.where(u > 0, lo + (hi - lo) * a, 0) + np.where(v > 0, lo + (hi - lo) * b, 0)
                    corners.append(p)
                k = len(P)
                P += corners
                N += [n] * 4
                T += [u] * 4
                B += [v] * 4
                q = [k, k + 1, k + 2, k + 3]
                c = np.cross(corners[1] - corners[0], corners[2] - corners[0])
                if c.dot(n) < 0:
                    q = [k, k + 3, k + 2, k + 1]
                tris += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
        P = np.array(P) @ R.T + np.asarray(t, float)
        N, T, B = np.array(N) @ R.T, np.array(T) @ R.T, np.array(B) @ R.T
        UV = np.tile(np.asarray(uv, float), (len(P), 1))
        self.add(tex, shd, P, N, T, B, UV, np.array(tris))

    def children(self):
        for (tex, shd), g in self.groups.items():
            yield tex, shd, *(np.concatenate(x) for x in g[:6])


def build(check=False):
    body = read_children(SRC / "equipments" / "item_datchik1.ogf")
    fan = read_children(SRC / "physics" / "decor" / "ventilator_mike.ogf")
    cam = read_children(SRC / "equipments" / "camera.ogf")
    if check:
        for name, parts in (("datchik1", body), ("ventilator_mike", fan), ("camera", cam)):
            for k, p in enumerate(parts):
                print(f"{name} child {k} {p[0]} ({p[1]}): {len(p[7])} tris, stock winding {winding(p[2], p[3], p[7]):.2f}")

    m = Mesh()
    # body: the sensor box (0.14 x 0.06 x 0.26 m, long along z) 1.15x, its middle at the origin
    bc = np.array([0.0, (0.001 + 0.062) / 2, 0.0])
    for part in body:
        m.add_part(part, s=1.15, centre=bc)
    # camera: the security camera's lens, half size, under the nose looking forward
    lens = cam[1]
    lc = (lens[2].min(0) + lens[2].max(0)) / 2
    m.add_part(lens, s=0.55, t=(0, -0.045, 0.155), centre=lc)
    m.add_box((-0.03, -0.03, -0.012), (0.03, 0.03, 0.0), t=(0, -0.045, 0.155))  # its housing behind the glass
    # propellers: the fan's blades lie in xy with the axis along z; turned so the axis is +y, shrunk to ~0.17 m
    blades, hub = fan[1], fan[0]
    fc = np.array([0.0, 0.0, (blades[2][:, 2].min() + blades[2][:, 2].max()) / 2])
    R_up = rot((1, 0, 0), -90)  # +z -> +y
    for sx in (-1, 1):
        for sz_ in (-1, 1):
            c = np.array([sx * ARM / np.sqrt(2), ROTOR_Y, sz_ * ARM / np.sqrt(2)])
            spin = rot((0, 1, 0), 37 * sx + 71 * sz_)  # each one stopped at its own angle
            m.add_part(blades, R=spin @ R_up, s=0.105, t=c, centre=fc)
            m.add_part(hub, R=spin @ R_up, s=0.14, t=c + (0, 0.004, 0), centre=np.array([0, 0, -0.113]))
            # motor under the propeller, arm from the body's corner to it
            m.add_box((-0.016, -0.03, -0.016), (0.016, 0.0, 0.016), t=c)
            d = np.array([c[0], 0.0, c[2]])
            length = np.linalg.norm(d)
            yaw = np.degrees(np.arctan2(d[0], d[2]))
            m.add_box((-0.009, -0.008, 0.0), (0.009, 0.008, length), R=rot((0, 1, 0), yaw), t=(0, ROTOR_Y - 0.035, 0))
    # skids
    for sx in (-1, 1):
        m.add_box((-0.006, -0.006, -0.12), (0.006, 0.006, 0.12), t=(sx * 0.07, -0.085, 0))
        for sz_ in (-1, 1):
            m.add_box((-0.005, -0.05, -0.005), (0.005, 0.0, 0.005), t=(sx * 0.06, -0.035, sz_ * 0.07))

    allP = np.concatenate([c[2] for c in m.children()])
    lo, hi = allP.min(0), allP.max(0)
    bn = struct.pack("<I", 1) + sz("drone") + sz("") + struct.pack("<9f3f3f", 1, 0, 0, 0, 1, 0, 0, 0, 1,
                                                                     *((lo + hi) / 2), *((hi - lo) / 2))
    box = struct.pack("<9f3f3f", 1, 0, 0, 0, 1, 0, 0, 0, 1, *((lo + hi) / 2), *((hi - lo) / 2))
    ik = struct.pack("<I", 1) + sz("default_object")
    ik += struct.pack("<HH", 1, 0) + box + b"\0" * 16 + b"\0" * 32  # SBoneShape: box
    ik += struct.pack("<I", 0) + struct.pack("<12f", *([0, 0, 1, 1] * 3))  # SJointIKData: rigid
    ik += struct.pack("<2fI3f", 1, 1, 0, 0, 0, 0)
    ik += struct.pack("<3f3f", 0, 0, 0, 0, 0, 0)
    ik += struct.pack("<f3f", MASS, *((lo + hi) / 2))

    children = b""
    stats = []
    for ci, (tex, shd, P, N, T, B, UV, tris) in enumerate(m.children()):
        verts = bytearray(struct.pack("<II", VF_1L, len(P)))
        for v in range(len(P)):
            verts += struct.pack("<12f2fI", *P[v], *N[v], *T[v], *B[v], UV[v][0], UV[v][1], 0)
        idx = struct.pack("<I", tris.size) + struct.pack(f"<{tris.size}H", *tris.reshape(-1).tolist())
        child = chunk(OGF_HEADER, header(MT_SKELETON_GEOMDEF_ST, P))
        child += chunk(OGF_TEXTURE, sz(tex) + sz(shd))
        child += chunk(OGF_VERTICES, bytes(verts)) + chunk(OGF_INDICES, idx)
        children += chunk(ci, child)
        stats.append(f"{tex} ({shd}) {len(P)} verts {len(tris)} tris winding {winding(P, N, tris):.2f}")

    ogf = chunk(OGF_HEADER, header(MT_SKELETON_RIGID, allP))
    ogf += chunk(OGF_CHILDREN, children)
    ogf += chunk(OGF_S_BONE_NAMES, bn)
    ogf += chunk(OGF_S_IKDATA, ik)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(ogf)
    print(f"wrote {OUT} ({len(ogf) / 1024:.0f} KB), size {np.round(hi - lo, 3)} m, centre {np.round((lo + hi) / 2, 3)}")
    for s in stats:
        print("  " + s)


if __name__ == "__main__":
    build("--check" in sys.argv)

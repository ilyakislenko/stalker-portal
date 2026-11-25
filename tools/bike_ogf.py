"""A junk motorbike for testing the two-wheeler (pm_car.script, engine E51) before the real models are in: put together
from the game's own meshes and tubes of our own - no outside assets.
  python tools/bike_ogf.py         (numpy; the universal-modder venv's python has it)
  in:  _gen/ogf_src/meshes/... (tools/xrdb_unpack.py from the user's own game archives):
         physics/vehicles/niva/veh_niva_u_01.ogf   the wheels (narrowed to a motorbike's), the headlight's lens, and the
                                                   Niva's bones' physics records (the wheels' joints are copied)
         physics/balon/kanistra.ogf                the fuel tank: a jerrycan
  out: _gen/gamedata/meshes/portal_mod/pm_bike_junk.ogf  (never committed: made of the game's meshes)
The frame, the fork, the handlebar, the boxer engine (a Ural's two cylinders sticking out sideways), the exhaust and the
fenders are tubes and boxes of our own with the game's rusty metal tiled on them.
Like the game's cars (veh_niva_u_01): MT_SKELETON_RIGID, one-link vertices in model space, +z forward, +y up, the origin
on the ground under the middle of the wheelbase. Bones: root (the physics box), back_axle -> back_wheel and
front_axle -> front_wheel (jtWheel, the Niva's joint records), fork (the car's `steer` bone: CCar::cb_Steer turns it
about its local z, which lies along the steering head, so the fork, the handlebar and the headlight turn as on a real
bike), headlight (the lights' bone, facing forward), exhaust, seat (driver_place). The car definition is the include in
the userdata: config/models/vehicles/pm_bike_junk.ltx (ours, in mod/gamedata).
"""
import math
import struct
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from p2_gun_ogf import (OGF_HEADER, OGF_TEXTURE, OGF_VERTICES, OGF_INDICES, OGF_CHILDREN, OGF_S_BONE_NAMES,  # noqa: E402
                        OGF_S_IKDATA, MT_SKELETON_GEOMDEF_ST, chunk, sz, header, set_hpb)
from drone_ogf import chunks, cstr, winding  # noqa: E402

SRC = ROOT / "_gen" / "ogf_src" / "meshes"
NIVA = SRC / "physics" / "vehicles" / "niva" / "veh_niva_u_01.ogf"
CAN = SRC / "physics" / "balon" / "kanistra.ogf"
OUT = ROOT / "_gen" / "gamedata" / "meshes" / "portal_mod" / "pm_bike_junk.ogf"
USERDATA = '#include "models\\vehicles\\pm_bike_junk.ltx"'
OGF_S_USERDATA = 17
MT_SKELETON_RIGID = 10
VF_1L = 0x12071980

RUST, DARK = "mtl\\mtl_rusty_0", "mtl\\mtl_rust_dark_iov"
MODEL = "models\\model"
TILE = 0.6  # metres per repeat of the tiled metal

# the layout (metres, model space)
R_W = 0.315  # wheel radius
Z_BACK, Z_FRONT = -0.68, 0.72  # axles
HEAD_LO, HEAD_HI = np.array([0, 0.90, 0.527]), np.array([0, 1.04, 0.48])  # the steering head tube
FRONT_AXLE = np.array([0, R_W, Z_FRONT])
STEER_AXIS = HEAD_HI - FRONT_AXLE
STEER_AXIS /= np.linalg.norm(STEER_AXIS)  # up and back: the fork turns about the line through the head and the axle
SEAT = np.array([0, 0.92, -0.25])  # the rider's place (the actor's vehicle pose is attached here)

# bones: name, parent, model-space position, model-space rotation rows (i, j, k)
EYE = np.eye(3)


def rows_facing(k, up=(0, 1, 0)):
    """Rotation rows with k along `k` and j as close to `up` as it can be."""
    k = np.asarray(k, float) / np.linalg.norm(k)
    i = np.cross(np.asarray(up, float), k)
    if np.linalg.norm(i) < 1e-6:
        i = np.array([1.0, 0, 0])
    i /= np.linalg.norm(i)
    j = np.cross(k, i)
    # X-Ray's rows for HPB: i = right, j = up, k = forward with i x j = k in its left-handed sense; pick the sign that
    # set_hpb reproduces
    m = np.array([i, j, k])
    if np.linalg.det(m) < 0:
        m[0] = -m[0]
    return m


FORK_ROWS = np.array([[1.0, 0, 0], np.cross(STEER_AXIS, [1.0, 0, 0]), STEER_AXIS])
if np.linalg.det(FORK_ROWS) < 0:
    FORK_ROWS[0] = -FORK_ROWS[0]

BONES = [
    ("root", "", np.array([0, 0.55, 0.0]), EYE),
    ("back_axle", "root", np.array([0, R_W, Z_BACK]), EYE),
    ("back_wheel", "back_axle", np.array([0, R_W, Z_BACK]), None),  # rotation copied from the Niva's wheel
    ("front_axle", "root", FRONT_AXLE.copy(), EYE),
    ("front_wheel", "front_axle", FRONT_AXLE.copy(), None),
    ("fork", "root", HEAD_HI.copy(), FORK_ROWS),
    ("headlight", "fork", np.array([0, 0.93, 0.66]), EYE),
    ("exhaust", "root", np.array([0.20, 0.28, -0.84]), set_hpb(math.pi, 0, 0)),
    ("seat", "root", SEAT.copy(), EYE),
    ("peg_left", "root", np.array([-0.25, 0.33, -0.10]), EYE),  # footpegs: the lab reads the roll off them
    ("peg_right", "root", np.array([0.25, 0.33, -0.10]), EYE),
]
BONE_ID = {b[0]: k for k, b in enumerate(BONES)}


# ---------------------------------------------------------------- reading the game's meshes
def read_children(path):
    """[(texture, shader, P, N, T, B, UV, bone, tris)] - every child's full-detail triangles."""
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
            if 6 in c:
                off, ntri, _ = struct.unpack_from("<iHH", c[6], 20)
                idx = idx[off:off + ntri * 3]
            out.append((tex, shd, a["p"].astype(float), a["n"].astype(float), a["t"].astype(float),
                        a["b"].astype(float), a["uv"].astype(float), a["m"].astype(int), idx.reshape(-1, 3)))
    return out


def select_bone(part, bone):
    """The triangles of a child whose vertices are all on `bone`, compacted."""
    tex, shd, P, N, T, B, UV, M, tris = part
    keep = (M[tris] == bone).all(1)
    tris = tris[keep]
    used = np.unique(tris)
    remap = -np.ones(len(P), int)
    remap[used] = np.arange(len(used))
    return tex, shd, P[used], N[used], T[used], B[used], UV[used], remap[tris]


def niva_ik_records():
    """{bone name: raw IK record bytes} from the Niva (to copy the wheels' joints)."""
    d = dict(chunks(NIVA.read_bytes()))
    nb = d[OGF_S_BONE_NAMES]
    n = struct.unpack_from("<I", nb, 0)[0]
    names, i = [], 4
    for _ in range(n):
        nm, i = cstr(nb, i)
        _, i = cstr(nb, i)
        i += 60
        names.append(nm)
    ik, i, out = d[OGF_S_IKDATA], 0, {}
    for nm in names:
        start = i
        vers = struct.unpack_from("<I", ik, i)[0]
        i += 4
        _, i = cstr(ik, i)
        i += 112 + 4 + 48 + 20 + (4 if vers > 0 else 0) + 24 + 16
        out[nm] = (vers, ik[start:i])
    return out


# ---------------------------------------------------------------- building
class Mesh:
    """Parts grouped by (texture, shader) -> one child each; every vertex carries its bone."""

    def __init__(self):
        self.groups = {}

    def add(self, tex, shd, P, N, T, B, UV, tris, bone):
        g = self.groups.setdefault((tex, shd), [[], [], [], [], [], [], [], 0])
        for k, x in enumerate((P, N, T, B, UV)):
            g[k].append(np.asarray(x, float))
        g[5].append(np.full(len(P), BONE_ID[bone], int))
        g[6].append(np.asarray(tris) + g[7])
        g[7] += len(P)

    def add_part(self, part, bone, R=EYE, s=(1, 1, 1), t=(0, 0, 0), centre=(0, 0, 0)):
        """A game mesh: centred, scaled per axis (normals by the inverse), turned by R, moved to t."""
        tex, shd, P, N, T, B, UV, tris = part
        s = np.asarray(s, float)
        P = ((P - np.asarray(centre, float)) * s) @ R.T + np.asarray(t, float)
        nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)  # noqa: E731
        N = nrm((N / s) @ R.T)
        T, B = nrm((T * s) @ R.T), nrm((B * s) @ R.T)
        if np.prod(np.sign(s)) < 0:
            tris = tris[:, ::-1]
        self.add(tex, shd, P, N, T, B, UV, tris, bone)

    def tube(self, a, b, r, bone, tex=RUST, sides=8, cap=True):
        """A pipe from a to b: an n-sided prism, the tiled texture wrapped round it."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        axis = b - a
        length = np.linalg.norm(axis)
        k = axis / length
        u = np.cross(k, [0, 1, 0]) if abs(k[1]) < 0.9 else np.cross(k, [1, 0, 0])
        u /= np.linalg.norm(u)
        v = np.cross(k, u)
        P, N, T, B, UV, tris = [], [], [], [], [], []
        for s in range(sides + 1):
            ang = 2 * math.pi * s / sides
            n = math.cos(ang) * u + math.sin(ang) * v
            tan = -math.sin(ang) * u + math.cos(ang) * v
            for end, p0 in ((0, a), (1, b)):
                P.append(p0 + n * r)
                N.append(n)
                T.append(tan)
                B.append(k)
                UV.append((s / sides * 2 * math.pi * r / TILE, end * length / TILE))
        for s in range(sides):
            q = [2 * s, 2 * s + 1, 2 * s + 3, 2 * s + 2]
            tris += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
        if cap:
            for end, p0, sign in ((0, a, -1), (1, b, 1)):
                c = len(P)
                P.append(p0)
                N.append(sign * k)
                T.append(u)
                B.append(v)
                UV.append((0.5 * r / TILE, 0.5 * r / TILE))
                for s in range(sides):
                    tris.append([c, 2 * s + end, 2 * (s + 1) + end])
        self.add_wound(tex, P, N, T, B, UV, tris, bone)

    def box(self, lo, hi, bone, tex=RUST, R=EYE, t=(0, 0, 0)):
        lo, hi = np.asarray(lo, float), np.asarray(hi, float)
        P, N, T, B, UV, tris = [], [], [], [], [], []
        for axis in range(3):
            for sign in (-1, 1):
                n = np.zeros(3)
                n[axis] = sign
                ua, va = (axis + 1) % 3, (axis + 2) % 3
                k0 = len(P)
                for a_, b_ in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    p = np.where(n > 0, hi, lo).astype(float)
                    p[ua] = lo[ua] + (hi[ua] - lo[ua]) * a_
                    p[va] = lo[va] + (hi[va] - lo[va]) * b_
                    P.append(p)
                    N.append(n)
                    T.append(np.eye(3)[ua])
                    B.append(np.eye(3)[va])
                    UV.append((p[ua] / TILE, p[va] / TILE))
                tris += [[k0, k0 + 1, k0 + 2], [k0, k0 + 2, k0 + 3]]
        P = np.array(P) @ R.T + np.asarray(t, float)
        self.add_wound(tex, P, np.array(N) @ R.T, np.array(T) @ R.T, np.array(B) @ R.T, UV, tris, bone)

    def arc(self, centre, radius, a0, a1, width, bone, tex=RUST, steps=10, thick=0.012):
        """A fender: a curved strip round an axle (angles in degrees from +z towards +y, in the yz plane)."""
        c = np.asarray(centre, float)
        P, N, T, B, UV, tris = [], [], [], [], [], []
        for s in range(steps + 1):
            ang = math.radians(a0 + (a1 - a0) * s / steps)
            n = np.array([0, math.sin(ang), math.cos(ang)])
            tan = np.array([0, math.cos(ang), -math.sin(ang)])
            for side in (-1, 1):
                for layer, rr, nn in ((0, radius, n), (1, radius - thick, -n)):
                    P.append(c + n * rr + np.array([side * width / 2, 0, 0]))
                    N.append(nn)
                    T.append(tan)
                    B.append([1, 0, 0])
                    UV.append((side * width / 2 / TILE, radius * math.radians(a1 - a0) * s / steps / TILE))
        for s in range(steps):
            for layer in (0, 1):
                q = [4 * s + layer, 4 * s + 2 + layer, 4 * s + 6 + layer, 4 * s + 4 + layer]
                tris += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
        self.add_wound(tex, P, N, T, B, UV, tris, bone)

    def add_wound(self, tex, P, N, T, B, UV, tris, bone):
        """Triangles turned the stock way round ((p1-p0)x(p2-p0) along the vertex normal)."""
        P, N = np.asarray(P, float), np.asarray(N, float)
        tris = np.asarray(tris, int)
        c = np.cross(P[tris[:, 1]] - P[tris[:, 0]], P[tris[:, 2]] - P[tris[:, 0]])
        flip = (c * N[tris].mean(1)).sum(1) < 0
        tris[flip] = tris[flip][:, ::-1]
        self.add(tex, MODEL, P, N, T, B, UV, tris, bone)

    def children(self):
        for (tex, shd), g in self.groups.items():
            yield tex, shd, *(np.concatenate(x) for x in g[:7])


def bone_records(lo_root, hi_root):
    """OGF_S_BONE_NAMES and OGF_S_IKDATA for BONES (positions and rotations local to the parent)."""
    niva = niva_ik_records()
    model_rows = {}
    for name, parent, pos, rows in BONES:
        if rows is None:  # a wheel: the Niva's wheel's rotation (its joint axes) in model space
            rec = niva["front_left_wheel"][1]
            rot = struct.unpack_from("<3f", rec, len(rec) - 40)
            rows = set_hpb(-rot[1], -rot[0], -rot[2])
        model_rows[name] = (np.asarray(pos, float), np.asarray(rows, float))
    bn = struct.pack("<I", len(BONES))
    ik = b""
    for name, parent, _, _ in BONES:
        pos, rows = model_rows[name]
        if parent:
            ppos, prows = model_rows[parent]
            lrows = rows @ prows.T  # child's axes in the parent's frame (rows are row vectors)
            lpos = (pos - ppos) @ prows.T
        else:
            lrows, lpos = rows, pos
        # the XYZi euler: bind = setXYZi(rot) = setHPB(-rot.y, -rot.x, -rot.z)
        i, j, k = lrows
        p = math.asin(max(-1.0, min(1.0, k[1])))
        h = math.atan2(-k[0], k[2])
        b = math.atan2(-i[1], j[1])
        assert np.abs(set_hpb(h, p, b) - lrows).max() < 1e-4, name
        rot = (-p, -h, -b)
        bn += sz(name) + sz(parent) + struct.pack("<9f3f3f", 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0.1, 0.1, 0.1)
        if name in ("back_wheel", "front_wheel"):
            vers, rec = niva["front_left_wheel" if name == "front_wheel" else "back_left_wheel"]
            rec = bytearray(rec)
            mtl_end = rec.index(b"\0", 4) + 1
            # sphere radius (SBoneShape: type, flags, obb(60), sphere(16) - its radius is the last float)
            struct.pack_into("<4f", rec, mtl_end + 4 + 60, 0, 0, 0, R_W)
            struct.pack_into("<3f3f", rec, len(rec) - 40, *rot, *lpos)
            struct.pack_into("<f3f", rec, len(rec) - 16, 10.0, 0, 0, 0)
            ik += bytes(rec)
            continue
        ik += struct.pack("<I", 1) + sz("objects\\car_cabine")
        if name == "root":  # the body's box: the frame, the engine, the tank and the seat
            c, half = (lo_root + hi_root) / 2 - pos, (hi_root - lo_root) / 2
            ik += struct.pack("<HH", 1, 0) + struct.pack("<9f3f3f", 1, 0, 0, 0, 1, 0, 0, 0, 1, *c, *half)
        else:
            ik += struct.pack("<HH", 0, 0) + b"\0" * 60
        ik += b"\0" * 16 + b"\0" * 32  # sphere, cylinder
        ik += struct.pack("<I", 0) + struct.pack("<12f", *([0, 0, 1, 1] * 3))  # rigid
        ik += struct.pack("<2fI2f", 1, 1, 0, 0, 0) + struct.pack("<f", 1.0)  # spring, damping, flags, breaks, friction
        ik += struct.pack("<3f3f", *rot, *lpos)
        mass = 160.0 if name == "root" else 1.0
        com = np.array([0, -0.05, -0.05]) if name == "root" else np.zeros(3)
        ik += struct.pack("<f3f", mass, *com)
    return bn, ik


def build():
    niva = read_children(NIVA)
    can = read_children(CAN)[0]
    m = Mesh()

    # ---- wheels: the Niva's front left wheel (tyre + rim), 0.2 m -> 0.1 m wide, r 0.34 -> R_W
    wc = np.array([-0.75, 0.34, 1.43])
    for child in niva:
        if child[0] in ("veh\\veh_nivawheels1", "veh\\veh_nivawheels1a"):
            part = select_bone(child, 7)
            k = R_W / 0.34
            for bone, z in (("back_wheel", Z_BACK), ("front_wheel", Z_FRONT)):
                m.add_part(part, bone, s=(0.5, k, k), t=(0, R_W, z), centre=wc)
    # ---- the headlight's lens (the Niva's left one, self-lit)
    lens = [c for c in niva if c[1] == "models\\selflight"][0]
    lens = select_bone(lens, 10)
    lc = (lens[2].min(0) + lens[2].max(0)) / 2
    m.add_part(lens, "fork", s=(0.75, 0.85, 1), t=(0, 0.93, 0.655), centre=lc)
    m.tube((0, 0.93, 0.53), (0, 0.93, 0.65), 0.085, "fork")  # its housing, against the fork legs

    # ---- the frame
    m.tube(HEAD_LO, HEAD_HI, 0.032, "root")  # steering head
    m.tube((0, 0.985, 0.50), (0, 0.86, -0.42), 0.022, "root")  # top tube
    m.tube((0, 0.92, 0.52), (0, 0.30, 0.24), 0.022, "root")  # down tube
    m.tube((0, 0.30, 0.24), (0, 0.30, -0.26), 0.02, "root")  # cradle
    m.tube((0, 0.30, -0.26), (0, 0.87, -0.33), 0.02, "root")  # seat post
    for sx in (-1, 1):
        m.tube((sx * 0.08, 0.36, -0.22), (sx * 0.08, R_W, Z_BACK), 0.018, "root")  # swingarm
        m.tube((sx * 0.09, 0.33, Z_BACK + 0.06), (sx * 0.09, 0.86, -0.46), 0.022, "root", tex=DARK)  # rear shocks
        m.tube((sx * 0.08, R_W, Z_BACK), (sx * 0.065, R_W, Z_BACK), 0.03, "root", tex=DARK)  # axle nut
    m.arc((0, R_W, Z_BACK), R_W + 0.06, 40, 175, 0.15, "root")  # rear fender
    m.box((-0.12, 0.30, -0.95), (0.12, 0.34, -0.80), "root", tex=DARK)  # number plate bracket

    # ---- the engine: a crankcase and two cylinders out to the sides (a Ural's boxer)
    m.box((-0.13, 0.24, -0.20), (0.13, 0.50, 0.20), "root", tex=DARK)
    for sx in (-1, 1):
        m.tube((sx * 0.12, 0.42, 0.10), (sx * 0.30, 0.44, 0.13), 0.065, "root", tex=DARK, sides=10)
        m.tube((sx * 0.30, 0.44, 0.13), (sx * 0.34, 0.45, 0.14), 0.075, "root", sides=10)  # head
    # exhaust on the right: from the head down and back to a muffler
    m.tube((0.30, 0.38, 0.15), (0.22, 0.25, 0.02), 0.028, "root")
    m.tube((0.22, 0.25, 0.02), (0.20, 0.27, -0.45), 0.028, "root")
    m.tube((0.20, 0.27, -0.45), (0.20, 0.28, -0.84), 0.048, "root", sides=10)

    # ---- the tank: the jerrycan along the top tube, ~0.5 m long
    cP = can[2]
    cl, ch = cP.min(0), cP.max(0)
    size = ch - cl
    order = np.argsort(size)  # thinnest -> width (x), middle -> height (y), longest -> length (z)
    Rc = np.zeros((3, 3))
    for dst, src in enumerate(order):
        Rc[dst, src] = 1.0
    if np.linalg.det(Rc) < 0:
        Rc[0] = -Rc[0]
    sc = np.array([0.24, 0.22, 0.50])[np.argsort(order)] / size  # per source axis
    m.add_part(can[:7] + (can[8],), "root", R=Rc, s=sc, t=(0, 1.02, 0.17), centre=(cl + ch) / 2)

    # ---- the seat: a slab on the frame; footpegs
    for sx in (-1, 1):
        m.tube((sx * 0.13, 0.33, -0.10), (sx * 0.27, 0.33, -0.10), 0.016, "root", tex=DARK)
    m.box((-0.12, 0.865, -0.52), (0.12, 0.93, -0.06), "root", tex=DARK)
    # ---- the fork: legs from the yoke to the axle, the handlebar with grips, the front fender
    for sx in (-1, 1):
        m.tube((sx * 0.085, 1.00, 0.49), (sx * 0.085, R_W, Z_FRONT), 0.024, "fork")
        m.tube((sx * 0.085, 1.03, 0.475), (sx * 0.12, 1.13, 0.40), 0.014, "fork")  # risers
        m.tube((sx * 0.30, 1.13, 0.40), (sx * 0.40, 1.13, 0.40), 0.02, "fork", tex=DARK)  # grips
    m.box((-0.12, 0.99, 0.46), (0.12, 1.05, 0.53), "fork")  # top yoke
    m.tube((-0.36, 1.13, 0.40), (0.36, 1.13, 0.40), 0.014, "fork")  # handlebar
    m.arc((0, R_W, Z_FRONT), R_W + 0.055, -20, 120, 0.13, "fork")  # front fender

    # the body's physics box: what is on the root bone, above the wheels' tops
    allP = np.concatenate([c[2] for c in m.children()])
    rootP = np.concatenate([c[2][c[7] == 0] for c in m.children()])
    lo_root, hi_root = rootP.min(0), rootP.max(0)
    lo_root[1] = max(lo_root[1], 0.40)
    lo_root[2], hi_root[2] = max(lo_root[2], Z_BACK + 0.05), min(hi_root[2], Z_FRONT - 0.15)
    bn, ik = bone_records(lo_root, hi_root)

    children, stats = b"", []
    for ci, (tex, shd, P, N, T, B, UV, M, tris) in enumerate(m.children()):
        verts = bytearray(struct.pack("<II", VF_1L, len(P)))
        for v in range(len(P)):
            verts += struct.pack("<12f2fI", *P[v], *N[v], *T[v], *B[v], UV[v][0], UV[v][1], int(M[v]))
        assert len(P) < 65536
        idx = struct.pack("<I", tris.size) + struct.pack(f"<{tris.size}H", *tris.reshape(-1).tolist())
        child = chunk(OGF_HEADER, header(MT_SKELETON_GEOMDEF_ST, P))
        child += chunk(OGF_TEXTURE, sz(tex) + sz(shd))
        child += chunk(OGF_VERTICES, bytes(verts)) + chunk(OGF_INDICES, idx)
        children += chunk(ci, child)
        stats.append(f"{tex} ({shd}) {len(P)} verts {len(tris)} tris, stock winding {winding(P, N, tris):.2f}")
    ogf = chunk(OGF_HEADER, header(MT_SKELETON_RIGID, allP))
    ogf += chunk(OGF_CHILDREN, children)
    ogf += chunk(OGF_S_BONE_NAMES, bn)
    ogf += chunk(OGF_S_IKDATA, ik)
    ogf += chunk(OGF_S_USERDATA, sz(USERDATA))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(ogf)
    lo, hi = allP.min(0), allP.max(0)
    print(f"wrote {OUT.relative_to(ROOT)} ({len(ogf) / 1024:.0f} KB), {np.round(lo, 2)}..{np.round(hi, 2)} m")
    print(f"  root box {np.round(lo_root, 2)}..{np.round(hi_root, 2)}")
    for s in stats:
        print("  " + s)


if __name__ == "__main__":
    build()

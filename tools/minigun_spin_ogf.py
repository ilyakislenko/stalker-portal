r"""The M134's world model with barrels that spin: CWR's rigid wpn_m134.ogf -> an animated model with spin cycles.

  python -I tools/minigun_spin_ogf.py     (universal-modder venv python: numpy; after tools/minigun_import.py)
  in : _gen/gamedata/meshes/portal_mod/m134/wpn_m134.ogf        (SKELETON_RIGID, no motions: nothing can turn)
  out: _gen/gamedata/meshes/portal_mod/m134/wpn_m134_spin.ogf   (SKELETON_ANIM, the [wpn_m134] visual)

The mesh, texture and shader are CWR's, byte for byte; only the skinning changes. The rotor (the six barrels and
their clamps: every vertex on CWR's bone dummy08, a closed set of triangles) goes on a chain of bones that turns it
about the barrel axis; everything else on one body bone. pm_minigun.script plays the cycles while the gun fires.

Every bone's bind pose is the identity at the model's origin, so the model is right with no cycle playing at all
(an animated bone with no blend gets the key Q=(0,0,0,0) T=0, which mk_xform makes the identity: AnimationKey-
Calculate.h MixInterlerp, vector.h mk_xform) - on the ground, in an NPC's hands, in an icon. The turn about an axis
off the origin is three bones, so key interpolation stays exact (a slerped rotation, constant translations):
  wpn_body -> rotor_pivot (T = c) -> rotor_spin (R about z) -> barrels (T = -c)   world = T(c) R T(-c)
Cycles (30 fps; a loop's last key repeats the first, since the engine wraps at count-1 frames, END_EPS = 1 frame):
  idle       the rest pose
  spin       22.5 deg a frame (675 deg/s): reads as a fast spin at 30 fps, below the 30 deg where six barrels strobe
  spin_down  stop at end: from 675 deg/s to rest in 32 frames (1.07 s), ending at 360 deg = the rest pose
"""
import math
import struct
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "_gen" / "gamedata" / "meshes" / "portal_mod" / "m134" / "wpn_m134.ogf"
OUT = SRC.with_name("wpn_m134_spin.ogf")

OGF_HEADER, OGF_VERTICES, OGF_CHILDREN = 1, 3, 9
OGF_S_BONE_NAMES, OGF_S_MOTIONS, OGF_S_SMPARAMS, OGF_S_IKDATA = 13, 14, 15, 16
MT_SKELETON_ANIM, MT_SKELETON_RIGID = 3, 10
VF_2L = 0x240E3300
V2L = np.dtype([("m", "<2u2"), ("p", "<3f4"), ("n", "<3f4"), ("t", "<3f4"), ("b", "<3f4"), ("w", "<f4"), ("uv", "<2f4")])
ESM_STOP_AT_END = 2
ROTOR_BONE = "dummy08"  # CWR's bone of the barrel cluster
BONES = [("wpn_body", ""), ("rotor_pivot", "wpn_body"), ("rotor_spin", "rotor_pivot"), ("barrels", "rotor_spin")]
STEP = 22.5  # degrees a frame while spinning
DOWN_FRAMES = 32


def chunks(b):
    o = 0
    while o + 8 <= len(b):
        cid, n = struct.unpack_from("<II", b, o)
        yield cid, b[o + 8:o + 8 + n]
        o += 8 + n


def chunk(cid, data):
    return struct.pack("<II", cid, len(data)) + data


def sz(text):
    return text.encode("cp1251") + b"\0"


def bone_names(data):
    n = struct.unpack_from("<I", data, 0)[0]
    o, out = 4, []
    for _ in range(n):
        e = data.index(b"\0", o)
        name = data[o:e].decode("cp1251")
        o = data.index(b"\0", e + 1) + 1 + 60
        out.append(name)
    return out


def obb(center, half):
    return struct.pack("<9f3f3f", 1, 0, 0, 0, 1, 0, 0, 0, 1, *center, *half)


def ik_bone(shape_box, mass, center):
    """S_IKDATA v1 for one bone: shape (box or none), rigid joint, identity bind, mass."""
    out = struct.pack("<I", 1) + sz("default_object")
    if shape_box is None:
        out += struct.pack("<HH", 0, 0) + b"\0" * 60
    else:
        out += struct.pack("<HH", 1, 0) + obb(*shape_box)
    out += b"\0" * 16 + b"\0" * 32  # sphere, cylinder
    out += struct.pack("<I", 0) + struct.pack("<12f", *([0, 0, 1, 1] * 3))  # SJointIKData: rigid
    out += struct.pack("<2fI3f", 1, 1, 0, 0, 0, 0)
    out += struct.pack("<3f3f", 0, 0, 0, 0, 0, 0)  # bind: identity
    out += struct.pack("<f3f", mass, *center)
    return out


def rz(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def stored_q(deg):
    """X-Ray key = conjugate of the Hamilton quaternion of the column-vector rotation, * 32767 (tools/p2_gun_ogf.py)."""
    h = math.radians(deg) / 2
    return np.round(np.array([0.0, 0.0, -math.sin(h), math.cos(h)]) * 32767).astype(np.int16)


def motion(name, angles, c):
    nf = len(angles)
    body = sz(name) + struct.pack("<I", nf)
    ident = np.tile(stored_q(0), (nf, 1))
    spin = np.array([stored_q(a) for a in angles])
    for keys, t in ((ident, (0, 0, 0)), (ident, (c[0], c[1], 0)), (spin, (0, 0, 0)), (ident, (-c[0], -c[1], 0))):
        body += struct.pack("<B", 0) + struct.pack("<I", 0) + keys.astype("<i2").tobytes() + struct.pack("<3f", *t)
    return body


def nearest(a, b):
    """Distance from each point of a to the nearest point of b."""
    out = np.empty(len(a))
    for i in range(0, len(a), 256):
        d = np.linalg.norm(a[i:i + 256, None, :] - b[None, :, :], axis=2)
        out[i:i + 256] = d.min(1)
    return out


def main():
    src = SRC.read_bytes()
    top = list(chunks(src))
    ids = [cid for cid, _ in top]
    names = bone_names(dict(top)[OGF_S_BONE_NAMES])
    hdr = dict(top)[OGF_HEADER]
    if hdr[1] != MT_SKELETON_RIGID or OGF_S_MOTIONS in ids:
        sys.exit(f"{SRC.name}: expected CWR's rigid model (type {hdr[1]}, chunks {ids})")
    rotor_id = names.index(ROTOR_BONE)

    # ---- children: re-skin the vertices, everything else byte for byte
    children, body_pts, rotor_pts = b"", [], []
    for k, child in chunks(dict(top)[OGF_CHILDREN]):
        sub = list(chunks(child))
        new = b""
        for cid, data in sub:
            if cid == OGF_VERTICES:
                fmt, n = struct.unpack_from("<II", data, 0)
                if fmt != VF_2L:
                    sys.exit(f"child {k}: vertex format {fmt:#x}, expected VF_2L")
                v = np.frombuffer(data[8:8 + n * V2L.itemsize], dtype=V2L).copy()
                rotor = np.all(v["m"] == rotor_id, axis=1)
                mixed = np.any(v["m"] == rotor_id, axis=1) & ~rotor
                if mixed.any():
                    sys.exit(f"child {k}: {mixed.sum()} vertices blend the rotor with the body")
                tris = np.frombuffer(dict(sub)[4][4:], dtype="<u2").reshape(-1, 3)
                split = rotor[tris].any(1) & ~rotor[tris].all(1)
                if split.any():
                    sys.exit(f"child {k}: {split.sum()} triangles join the rotor to the body")
                v["m"][rotor] = 3  # barrels
                v["m"][~rotor] = 0  # wpn_body
                v["w"] = 0
                body_pts.append(v["p"][~rotor])
                rotor_pts.append(v["p"][rotor])
                data = data[:8] + v.tobytes() + data[8 + n * V2L.itemsize:]
            new += chunk(cid, data)
        children += chunk(k, new)
    body, rot = np.concatenate(body_pts).astype(float), np.concatenate(rotor_pts).astype(float)
    if not len(rot):
        sys.exit(f"no vertices on {ROTOR_BONE}")

    # ---- the barrel axis: along z through the middle of the rotor's box. Checked by the rotor's symmetry: turned
    # 180 deg it lands on itself (the barrels are six-fold, the clamp discs' outlines only two-fold, so 60 deg is off
    # by up to ~12 mm on the discs' rims - harmless: every cycle comes back to a whole turn)
    blo, bhi, rlo, rhi = body.min(0), body.max(0), rot.min(0), rot.max(0)
    c = (rlo + rhi) / 2
    c[2] = 0
    half = nearest((rot - c) @ rz(180).T + c, rot)
    six = nearest((rot - c) @ rz(60).T + c, rot)
    print(f"rotor {len(rot)} vertices, box {np.round(rlo, 3)}..{np.round(rhi, 3)}; axis x {c[0]:.4f} y {c[1]:.4f} along z")
    print(f"turned 180 deg: nearest vertex max {half.max() * 1000:.2f} mm; 60 deg: max {six.max() * 1000:.1f} mm,"
          f" mean {six.mean() * 1000:.2f} mm")
    if half.max() > 0.001:
        sys.exit("the rotor does not land on itself turned about that axis: the spin would wobble")

    # ---- skeleton
    bn = struct.pack("<I", len(BONES))
    zero = ((0, 0, 0), (0, 0, 0))
    bbox = {"wpn_body": ((blo + bhi) / 2, (bhi - blo) / 2), "barrels": ((rlo + rhi) / 2, (rhi - rlo) / 2)}
    for name, parent in BONES:
        bn += sz(name) + sz(parent) + obb(*bbox.get(name, zero))
    ik = ik_bone(bbox["wpn_body"], 8.0, bbox["wpn_body"][0])
    ik += ik_bone(None, 1.0, (0, 0, 0)) + ik_bone(None, 1.0, (0, 0, 0))
    ik += ik_bone(bbox["barrels"], 2.0, bbox["barrels"][0])

    # ---- motions
    loop = [STEP * k for k in range(int(round(360 / STEP)) + 1)]  # 0 .. 360: the last key repeats the first
    down = [360 * (1 - (1 - k / DOWN_FRAMES) ** 2) for k in range(DOWN_FRAMES + 1)]  # 675 deg/s -> 0, ends at 360
    assert abs(down[1] - down[0] - STEP) < 1.0, "spin_down must start at the spin's speed"
    motions = [("idle", [0, 0], 0), ("spin", loop, 0), ("spin_down", down, ESM_STOP_AT_END)]
    smp = struct.pack("<HH", 3, 1) + sz("default") + struct.pack("<H", len(BONES))
    for i, (name, _) in enumerate(BONES):
        smp += sz(name) + struct.pack("<I", i)
    smp += struct.pack("<H", len(motions))
    mot = chunk(0, struct.pack("<I", len(motions)))
    for mi, (name, angles, flags) in enumerate(motions):
        smp += sz(name) + struct.pack("<IHH4f", flags, 0, mi, 1.0, 1.0, 2.0, 2.0)
        mot += chunk(mi + 1, motion(name, angles, c))

    # ---- the model: header as SKELETON_ANIM, CWR's other chunks (DESC) kept
    out = b""
    for cid, data in top:
        if cid == OGF_HEADER:
            out += chunk(cid, data[:1] + bytes([MT_SKELETON_ANIM]) + data[2:])
        elif cid == OGF_CHILDREN:
            out += chunk(cid, children)
        elif cid == OGF_S_BONE_NAMES:
            out += chunk(cid, bn)
        elif cid == OGF_S_IKDATA:
            out += chunk(cid, ik)
        else:
            out += chunk(cid, data)
    out += chunk(OGF_S_SMPARAMS, smp) + chunk(OGF_S_MOTIONS, mot)

    # ---- check: read the written keys back and turn the rotor by them
    back = dict(chunks(out))
    assert bone_names(back[OGF_S_BONE_NAMES]) == [b for b, _ in BONES]
    m2 = dict(chunks(back[OGF_S_MOTIONS]))[2]  # spin
    o = m2.index(b"\0") + 1
    nf = struct.unpack_from("<I", m2, o)[0]
    o += 4 + 2 * (1 + 4 + nf * 8 + 12) + 1 + 4
    q = np.frombuffer(m2[o:o + nf * 8], dtype="<i2").reshape(nf, 4) / 32767
    k = int(round(180 / STEP))
    ang = math.degrees(2 * math.atan2(-q[k, 2], q[k, 3]))
    moved = nearest((rot - c) @ rz(ang).T + c, rot)
    print(f"spin: {nf} keys, key {k} turns {ang:.2f} deg, the rotor back on itself within {moved.max() * 1000:.2f} mm")
    if moved.max() > 0.002:
        sys.exit("the written spin keys do not turn the rotor about its axis")
    OUT.write_bytes(out)
    print(f"wrote {OUT.relative_to(ROOT)} ({len(out) / 1024:.0f} KB): {len(BONES)} bones, motions "
          + ", ".join(f"{n} ({len(a)} keys)" for n, a, _ in motions))


if __name__ == "__main__":
    main()

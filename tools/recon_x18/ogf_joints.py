"""Print bone names, parents and IK/joint data (OGF_S_IKDATA, chunk 16) of an OGF.
Layout per OGSR Layers/xrRender/SkeletonCustom.cpp + xr_3da/bone.h (SBoneShape 112 bytes, SJointIKData)."""
import math
import struct
import sys

JT = {0: "rigid", 1: "cloth", 2: "joint", 3: "wheel", 4: "none", 5: "slider"}


def chunks(b):
    i = 0
    out = {}
    while i + 8 <= len(b):
        cid, size = struct.unpack_from("<II", b, i)
        out[cid & 0x7FFFFFFF] = b[i + 8:i + 8 + size]
        i += 8 + size
    return out


def sz(b, p):
    e = b.index(b"\0", p)
    return b[p:e].decode("cp1251", "replace"), e + 1


for path in sys.argv[1:]:
    b = open(path, "rb").read()
    ch = chunks(b)
    names = []
    bn = ch[13]
    n = struct.unpack_from("<I", bn, 0)[0]
    p = 4
    for _ in range(n):
        nm, p = sz(bn, p)
        par, p = sz(bn, p)
        obb = struct.unpack_from("<15f", bn, p); p += 60
        names.append((nm, par))
    print("==", path.split("\\")[-1].split("/")[-1], "bones", n)
    ik = ch.get(16)
    p = 0
    for nm, par in names:
        vers = struct.unpack_from("<I", ik, p)[0]; p += 4
        mtl, p = sz(ik, p)
        stype, sflags = struct.unpack_from("<HH", ik, p)
        box = struct.unpack_from("<15f", ik, p + 4)
        p += 112
        jtype = struct.unpack_from("<I", ik, p)[0]; p += 4
        lim = [struct.unpack_from("<4f", ik, p + 16 * k) for k in range(3)]; p += 48
        spring, damp = struct.unpack_from("<2f", ik, p); p += 8
        ikflags = struct.unpack_from("<I", ik, p)[0]; p += 4
        bf, bt = struct.unpack_from("<2f", ik, p); p += 8
        fr = None
        if vers > 0:
            fr = struct.unpack_from("<f", ik, p)[0]; p += 4
        rot = struct.unpack_from("<3f", ik, p); p += 12
        pos = struct.unpack_from("<3f", ik, p); p += 12
        mass = struct.unpack_from("<f", ik, p)[0]; p += 4
        com = struct.unpack_from("<3f", ik, p); p += 12
        lims = ", ".join(f"ax{k}: [{math.degrees(l[0]):.1f}, {math.degrees(l[1]):.1f}] deg" for k, l in enumerate(lim))
        print(f"  bone {nm!r} parent {par!r} mtl {mtl} shape {stype} joint {JT.get(jtype, jtype)} limits {lims} "
              f"friction {fr} bind_rot {tuple(round(x, 3) for x in rot)} bind_pos {tuple(round(x, 3) for x in pos)} "
              f"mass {mass:.1f} obb_half {tuple(round(x, 3) for x in box[12:15])} obb_c {tuple(round(x, 3) for x in box[9:12])}")
    print("  ik bytes used", p, "of", len(ik))

"""Dump an X-Ray (SoC/OGSR) .ogf: chunks, model type, children (texture, shader, vertex format and count, bounds,
bones used), bone names with parents. For finding a character model's head mesh before tools/t800_head.py swaps it.

  python tools/ogf_dump.py <file.ogf> [--bones]     (numpy)
Chunk ids and vertex layouts from OGSR (xr_3da/fmesh.h, Layers/xrRender/SkeletonX.cpp).
"""
import struct
import sys

import numpy as np

NAMES = {1: "HEADER", 2: "TEXTURE", 3: "VERTICES", 4: "INDICES", 6: "SWIDATA", 9: "CHILDREN", 13: "S_BONE_NAMES",
         14: "S_MOTIONS", 15: "S_SMPARAMS", 16: "S_IKDATA", 17: "S_USERDATA", 18: "S_DESC", 19: "S_MOTION_REFS",
         20: "SWICONTAINER", 21: "GCONTAINER", 22: "FASTPATH", 23: "S_LODS", 24: "S_MOTION_REFS2"}
TYPES = {0: "NORMAL", 1: "HIERRARHY", 2: "PROGRESSIVE", 3: "SKELETON_ANIM", 4: "SKELETON_GEOMDEF_PM",
         5: "SKELETON_GEOMDEF_ST", 6: "LOD", 7: "TREE_ST", 8: "PARTICLE_EFFECT", 9: "PARTICLE_GROUP",
         10: "SKELETON_RIGID", 11: "TREE_PM"}
VF_1L, VF_2L, VF_3W, VF_4W = 0x12071980, 0x240E3300, 0x481C6600, 0x6E2A9900
VSIZE = {VF_1L: 60, VF_2L: 64, VF_3W: 70, VF_4W: 76}


def chunks(b):
    i = 0
    while i + 8 <= len(b):
        cid, size = struct.unpack_from("<II", b, i)
        yield cid & 0x7FFFFFFF, b[i + 8:i + 8 + size]
        i += 8 + size


def cstr(b, i):
    j = b.index(b"\0", i)
    return b[i:j].decode("cp1251", "replace"), j + 1


def vertices(data):
    fmt, n = struct.unpack_from("<II", data, 0)
    vs = VSIZE.get(fmt)
    if not vs:
        return fmt, n, None, None
    raw = data[8:8 + n * vs]
    if fmt == VF_1L:
        a = np.frombuffer(raw, dtype=np.dtype([("p", "<3f4"), ("n", "<3f4"), ("t", "<3f4"), ("b", "<3f4"), ("uv", "<2f4"), ("m", "<u4")]))
        return fmt, n, a["p"], a["m"][:, None]
    if fmt == VF_2L:
        a = np.frombuffer(raw, dtype=np.dtype([("m", "<2u2"), ("p", "<3f4"), ("n", "<3f4"), ("t", "<3f4"), ("b", "<3f4"), ("w", "<f4"), ("uv", "<2f4")]))
        return fmt, n, a["p"], a["m"]
    return fmt, n, None, None


def model(b, depth, bones):
    pad = "  " * depth
    out = {}
    for cid, data in chunks(b):
        name = NAMES.get(cid, str(cid))
        if cid == 1:
            ver, typ, sh = struct.unpack_from("<BBH", data, 0)
            print(f"{pad}HEADER v{ver} type {TYPES.get(typ, typ)}")
        elif cid == 2:
            tex, i = cstr(data, 0)
            shd, _ = cstr(data, i)
            out["tex"] = (tex, shd)
            print(f"{pad}TEXTURE {tex}  shader {shd}")
        elif cid == 3:
            fmt, n, p, m = vertices(data)
            line = f"{pad}VERTICES fmt {fmt:#x} n {n}"
            if p is not None:
                lo, hi = p.min(0), p.max(0)
                used = sorted(set(m.ravel().tolist()))
                names = [bones[u] if u < len(bones) else u for u in used][:12]
                line += f" box {np.round(lo, 3).tolist()}..{np.round(hi, 3).tolist()} bones {names}{' ...' if len(used) > 12 else ''}"
            print(line)
        elif cid == 4:
            print(f"{pad}INDICES {struct.unpack_from('<I', data, 0)[0]}")
        elif cid == 9:
            print(f"{pad}CHILDREN")
            for k, sub in chunks(data):
                print(f"{pad}  child {k}:")
                model(sub, depth + 2, bones)
        elif cid in (19, 24):
            s = data.split(b"\0")[0].decode("cp1251", "replace") if cid == 19 else data[4:].replace(b"\0", b" ").decode("cp1251", "replace")
            print(f"{pad}{name} {s}")
        elif cid == 18:
            print(f"{pad}DESC {data[:120]!r}")
        else:
            print(f"{pad}{name} ({len(data)} bytes)")
    return out


def bone_names(b):
    for cid, data in chunks(b):
        if cid == 13:
            n = struct.unpack_from("<I", data, 0)[0]
            i, out = 4, []
            for _ in range(n):
                name, i = cstr(data, i)
                parent, i = cstr(data, i)
                i += 60  # obb: rotate 3x3, translate, halfsize
                out.append((name, parent))
            return out
    return []


def main():
    b = open(sys.argv[1], "rb").read()
    bn = bone_names(b)
    model(b, 0, [n for n, _ in bn])
    print(f"{len(bn)} bones")
    if "--bones" in sys.argv:
        for k, (n, p) in enumerate(bn):
            print(f"  {k:2d} {n} <- {p}")


if __name__ == "__main__":
    main()

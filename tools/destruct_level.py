"""Readers for an X-Ray (SoC, OGSR) level's baked files, for tools/destruct_build.py.

  level        fsL_SHADERS (shader/texture names), fsL_VISUALS (OGF chunks: header, GCONTAINER, FASTPATH, children)
  level.geom   fsL_VB (D3DVERTEXELEMENT9 decl + vertices), fsL_IB (u16 indices): the render geometry
  level.geomx  the same layout: position-only "fast" geometry for depth and shadow passes
  level.cform  hdrCFORM v4 + Fvector verts + 16-byte CDB::TRI (verts[3], material:14, flags:2, sector:16)
  gamemtl.xr   GAMEMTLS_CHUNK_MTLS -> GAMEMTL_CHUNK_MAIN: u32 id, stringZ name

Formats read from OGSR's source (xr_3da/xrLevel.h, fmesh.h, Layers/xrRenderPC_R4/r4_loader.cpp, Layers/xrRender/FVisual.cpp,
xrCDB/xrCDB.h, xr_3da/xr_area.cpp). Base UVs of static vertices: (short2 + tangent.w / binormal.w fraction) * 32/32768
(shaders/r3/common_functions.h unpack_tc_base).
"""
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
GAME = Path(r"E:\Games\S.T.A.L.K.E.R. Shadow of Chernobyl")
CACHE = ROOT / "_gen" / "_cache"  # files unpacked from the user's own archives (never committed)

FSL_SHADERS, FSL_VISUALS, FSL_VB, FSL_IB = 2, 3, 9, 10
OGF_HEADER, OGF_CHILDREN_L, OGF_TREEDEF2, OGF_GCONTAINER, OGF_FASTPATH = 1, 10, 12, 21, 22
MT_NORMAL, MT_HIERRARHY, MT_PROGRESSIVE = 0, 1, 2
TSIZE = {0: 4, 1: 8, 2: 12, 3: 16, 4: 4, 5: 4, 6: 4, 7: 8, 8: 4, 9: 8, 10: 4, 15: 4, 16: 8}


def unpack(files):
    """Make sure the given archive paths are in the cache (tools/xrdb_unpack.py, read-only on the game)."""
    missing = [f for f in files if not (CACHE / f.replace("\\", "/")).exists()]
    if missing:
        subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "xrdb_unpack.py"), str(GAME), str(CACHE), "--only", *missing],
                       check=True)
    return [CACHE / f.replace("\\", "/") for f in files]


def chunks(b, o=0, end=None):
    end = len(b) if end is None else end
    while o + 8 <= end:
        cid, sz = struct.unpack_from("<II", b, o)
        yield cid & 0x7FFFFFFF, o + 8, sz
        o += 8 + sz


def find(b, o, end, want):
    for cid, co, sz in chunks(b, o, end):
        if cid == want:
            return co, sz
    return None


class Geom:
    """level.geom / level.geomx: vertex buffers (raw rows + decl) and index buffers."""

    def __init__(self, path):
        b = Path(path).read_bytes()
        self.vb, self.decl, self.ib = [], [], []
        co, _ = find(b, 0, len(b), FSL_VB)
        o = co
        n = struct.unpack_from("<I", b, o)[0]
        o += 4
        for _ in range(n):
            els = []
            while True:
                stream, off, typ, meth, usage, uidx = struct.unpack_from("<HHBBBB", b, o)
                o += 8
                if stream == 0xFF:
                    break
                els.append((off, typ, usage, uidx))
            vcount = struct.unpack_from("<I", b, o)[0]
            o += 4
            vsize = max(e[0] + TSIZE[e[1]] for e in els)
            self.vb.append(np.frombuffer(b, np.uint8, vcount * vsize, o).reshape(vcount, vsize))
            self.decl.append(els)
            o += vcount * vsize
        co, _ = find(b, 0, len(b), FSL_IB)
        o = co
        n = struct.unpack_from("<I", b, o)[0]
        o += 4
        for _ in range(n):
            ic = struct.unpack_from("<I", b, o)[0]
            o += 4
            self.ib.append(np.frombuffer(b, np.uint16, ic, o))
            o += ic * 2

    def positions(self, vb):
        for off, typ, usage, uidx in self.decl[vb]:
            if usage == 0 and typ == 2:
                return np.ascontiguousarray(self.vb[vb][:, off:off + 12]).view(np.float32).reshape(-1, 3)
        raise ValueError("no float3 position")

    def uv0(self, vb):
        d = {(u, i): (off, t) for off, t, u, i in self.decl[vb]}
        if (5, 0) not in d:
            return None
        off, t = d[(5, 0)]
        raw = np.ascontiguousarray(self.vb[vb][:, off:off + TSIZE[t]])
        if t == 6:
            s = raw.view(np.int16).reshape(-1, 2).astype(np.float64)
            du = self.vb[vb][:, d[(6, 0)][0] + 3] / 255.0 if (6, 0) in d else 0.0
            dv = self.vb[vb][:, d[(7, 0)][0] + 3] / 255.0 if (7, 0) in d else 0.0
            return np.stack([s[:, 0] + du, s[:, 1] + dv], 1) * (32.0 / 32768.0)
        if t == 1:
            return raw.view(np.float32).reshape(-1, 2).astype(np.float64)
        return None


class Level:
    """`level`: shader names and the visuals (header, GCONTAINER, FASTPATH's GCONTAINER, child links)."""

    def __init__(self, path):
        b = Path(path).read_bytes()
        self.b = b
        co, _ = find(b, 0, len(b), FSL_SHADERS)
        n = struct.unpack_from("<I", b, co)[0]
        o = co + 4
        self.shaders = []
        for _ in range(n):
            e = b.index(b"\0", o)
            self.shaders.append(b[o:e].decode("cp1251"))
            o = e + 1
        co, sz = find(b, 0, len(b), FSL_VISUALS)
        self.visuals = [self._visual(vo, vo + vsz) for _, vo, vsz in chunks(b, co, co + sz)]

    def _visual(self, o, end):
        b = self.b
        h = find(b, o, end, OGF_HEADER)
        _, typ, sid = struct.unpack_from("<BBH", b, h[0])
        v = {"type": typ, "shader": sid, "bbox": struct.unpack_from("<6f", b, h[0] + 4)}
        g = find(b, o, end, OGF_GCONTAINER)
        if g:
            v["g"] = struct.unpack_from("<6I", b, g[0])
        f = find(b, o, end, OGF_FASTPATH)
        if f:
            g2 = find(b, f[0], f[0] + f[1], OGF_GCONTAINER)
            if g2:
                v["fast"] = struct.unpack_from("<6I", b, g2[0])
        return v

    def texture(self, i):
        """'ston\\ston_bort_j01' of 'default/ston\\ston_bort_j01,lmap#..'"""
        sh = self.shaders[self.visuals[i]["shader"]]
        return sh.split("/", 1)[-1].split(",")[0] if "/" in sh else sh.split(",")[0]


def visual_tris(lv, gm, i, key="g"):
    """(world tris n x 3 x 3, uv n x 3 x 2 or None, index offsets of each triangle's first index in its IB, ib id)."""
    vbid, vbase, vcnt, ibid, ibase, icnt = lv.visuals[i][key]
    idx = gm.ib[ibid][ibase:ibase + icnt].astype(np.int64) + vbase
    tri = gm.positions(vbid)[idx].reshape(-1, 3, 3).astype(np.float64)
    U = gm.uv0(vbid) if key == "g" else None
    uv = U[idx].reshape(-1, 3, 2) if U is not None else None
    offs = ibase + 3 * np.arange(icnt // 3, dtype=np.int64)
    return tri, uv, offs, ibid


def load_cform(path):
    b = Path(path).read_bytes()
    ver, nv, nf = struct.unpack_from("<III", b, 0)
    assert ver == 4, ver
    V = np.frombuffer(b, np.float32, nv * 3, 36).reshape(nv, 3)
    T = np.frombuffer(b, np.uint32, nf * 4, 36 + nv * 12).reshape(nf, 4)
    return V, T[:, :3], T[:, 3] & 0x3FFF


def load_gamemtl(path):
    b = Path(path).read_bytes()
    names = {}
    for cid, o, sz in chunks(b, 0, len(b)):
        if cid == 0x1002:
            for _, o2, sz2 in chunks(b, o, o + sz):
                for cid3, o3, sz3 in chunks(b, o2, o2 + sz2):
                    if cid3 == 0x1000:
                        mid = struct.unpack_from("<I", b, o3)[0]
                        e = b.index(b"\0", o3 + 4)
                        names[mid] = b[o3 + 4:e].decode("cp1251")
    return names

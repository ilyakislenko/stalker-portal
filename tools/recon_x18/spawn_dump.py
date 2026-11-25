"""Dump SoC all.spawn (version 118) objects + patrol paths + game graph levels.
Format per OGSR COMMON_AI (server_entity_wrapper.cpp, xrServer_Object_Base.cpp, xrServer_Objects_ALife.cpp,
graph_abstract_inline.h, patrol_path_storage.cpp, game_graph_inline.h).
usage: python -I spawn_dump.py <all.spawn> <game.graph> <out_dir>
"""
import json
import struct
import sys
from pathlib import Path


def chunks(buf):
    out = {}
    order = []
    p = 0
    while p + 8 <= len(buf):
        cid, size = struct.unpack_from("<II", buf, p)
        out[cid & 0x7FFFFFFF] = buf[p + 8:p + 8 + size]
        order.append(cid & 0x7FFFFFFF)
        p += 8 + size
    return out, order


class R:
    def __init__(self, b, p=0):
        self.b, self.p = b, p

    def u8(self):
        v = self.b[self.p]; self.p += 1; return v

    def u16(self):
        v = struct.unpack_from("<H", self.b, self.p)[0]; self.p += 2; return v

    def u32(self):
        v = struct.unpack_from("<I", self.b, self.p)[0]; self.p += 4; return v

    def f32(self):
        v = struct.unpack_from("<f", self.b, self.p)[0]; self.p += 4; return v

    def vec(self):
        v = struct.unpack_from("<3f", self.b, self.p); self.p += 12; return [round(x, 3) for x in v]

    def sz(self):
        e = self.b.index(b"\0", self.p)
        s = self.b[self.p:e].decode("cp1251", errors="replace"); self.p = e + 1; return s

    def left(self):
        return len(self.b) - self.p


def parse_obj(pkt):
    r = R(pkt)
    o = {}
    mid = r.u16()
    assert mid == 1, mid  # M_SPAWN
    o["section"] = r.sz()
    o["name"] = r.sz()
    r.u8(); r.u8()
    o["pos"] = r.vec()
    o["ang"] = r.vec()
    r.u16()
    o["id"] = r.u16()
    o["parent"] = r.u16()
    r.u16()
    flags = r.u16()
    ver = r.u16()
    o["ver"] = ver
    r.u16()  # script version
    cds = r.u16()
    r.p += cds
    o["spawn_id"] = r.u16()
    size = r.u16()
    state_end = r.p + size - 2
    sec0 = o["section"]
    if (sec0.startswith("stalker") and "outfit" not in sec0) or sec0.startswith("m_trader") or sec0 in ("m_barman", "m_osoznanie", "m_lesnik"):
        o["money"] = r.u32()
        o["specific_character"] = r.sz()
        r.u32()
        o["profile"] = r.sz()
        o["community_idx"] = struct.unpack("<i", struct.pack("<I", r.u32()))[0]
        r.u32(); r.u32()
        o["char_name"] = r.sz()
    # CSE_ALifeObject (ver 118)
    o["gv"] = r.u16()
    o["dist"] = round(r.f32(), 3)
    r.u32()  # direct control
    o["lv"] = r.u32()
    o["oflags"] = r.u32()
    o["custom"] = r.sz()
    o["story_id"] = r.u32()
    o["spawn_story_id"] = r.u32()
    sec = o["section"]
    rest = pkt[r.p:state_end]
    try:
        if rest and (32 < rest[0] < 127):  # visual name follows (dynamic object visual)
            o["visual"] = r.sz()
            r.u8()
            if sec.startswith("physic_object") or sec in ("physic_destroyable_object",) or "door" in sec:
                o["startup_anim"] = r.sz()
                o["ph_flags"] = r.u8()
                r.u16()
                if o["ph_flags"] & 4:  # flSavedData - skip parse
                    pass
                else:
                    o["ph_type"] = r.u32()
                    o["mass"] = round(r.f32(), 2)
                    o["fixed_bones"] = r.sz()
        elif rest:
            n = r.u8()
            shapes = []
            for _ in range(n):
                t = r.u8()
                if t == 0:
                    shapes.append({"sphere": [round(x, 3) for x in struct.unpack_from("<4f", pkt, r.p)]}); r.p += 16
                else:
                    m = struct.unpack_from("<12f", pkt, r.p); r.p += 48
                    shapes.append({"box": [round(x, 3) for x in m]})
            o["shapes"] = shapes
            o["restr_type"] = r.u8()
            if "level_changer" in sec:
                o["dest_gv"] = r.u16()
                o["dest_lv"] = r.u32()
                o["dest_pos"] = r.vec()
                o["dest_dir"] = r.vec()
                o["dest_level"] = r.sz()
                o["dest_point"] = r.sz()
                o["silent"] = r.u8()
    except Exception as e:  # noqa
        o["parse_err"] = str(e)
    return o


def load_graph_vertices(buf, with_edges=True):
    """CAbstractGraph::load: chunk0 count, chunk1 vertices (chunk i: 0 id, 1 data), chunk2 edges"""
    ch, _ = chunks(buf)
    verts = []
    c1, order = chunks(ch[1])
    for k in order:
        sub, _ = chunks(c1[k])
        verts.append((sub.get(0), sub.get(1)))
    edges = []
    if with_edges and 2 in ch:
        r = R(ch[2])
        while r.left() > 0:
            v0 = r.u32() if len(ch[2]) else 0
            n = r.u32()
            for _ in range(n):
                v1 = r.u32()
                w = r.f32()
                edges.append((v0, v1, w))
    return verts, edges


def main():
    spawn = Path(sys.argv[1]).read_bytes()
    graph = Path(sys.argv[2]).read_bytes()
    out = Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)

    # ---- game graph
    r = R(graph)
    gver = r.u8(); nv = r.u16(); ne = r.u32(); nd = r.u32(); r.p += 16
    nl = r.u8()
    levels = {}
    for _ in range(nl):
        name = r.sz(); off = r.vec(); lid = r.u8(); sect = r.sz(); r.p += 16
        levels[lid] = name
    vstart = r.p
    gvs = []
    for i in range(nv):
        lp = struct.unpack_from("<3f", graph, r.p)
        gp = struct.unpack_from("<3f", graph, r.p + 12)
        lid_node = struct.unpack_from("<I", graph, r.p + 24)[0]
        types = list(graph[r.p + 28:r.p + 32])
        eoff, poff = struct.unpack_from("<II", graph, r.p + 32)
        ncnt, dcnt = graph[r.p + 40], graph[r.p + 41]
        edges = []
        for k in range(ncnt):
            vid, dist = struct.unpack_from("<Hf", graph, vstart + eoff + 6 * k)
            edges.append((vid, round(dist, 2)))
        gvs.append({"gv": i, "level": levels[lid_node & 0xFF], "lv": lid_node >> 8,
                    "pos": [round(x, 3) for x in lp], "types": types, "edges": edges})
        r.p += 42
    (out / "game_graph.json").write_text(json.dumps({"version": gver, "levels": levels, "vertices": gvs}, indent=0, ensure_ascii=False), encoding="utf-8")

    # ---- all.spawn
    top, _ = chunks(spawn)
    hdr = R(top[0])
    hv = hdr.u32()
    verts, _ = load_graph_vertices(top[1], False)
    objs = []
    for vid, data in verts:
        dch, _ = chunks(data)
        sp = dch[0]
        n = struct.unpack_from("<H", sp, 0)[0]
        pkt = sp[2:2 + n]
        try:
            o = parse_obj(pkt)
        except Exception as e:
            o = {"err": str(e)}
        if "gv" in o and o["gv"] < len(gvs):
            o["level"] = gvs[o["gv"]]["level"]
        objs.append(o)
    (out / "objects.json").write_text(json.dumps(objs, indent=0, ensure_ascii=False), encoding="utf-8")

    # ---- patrol paths (chunk 3)
    paths = {}
    if 3 in top:
        pc, _ = chunks(top[3])
        cnt = struct.unpack_from("<I", pc[0], 0)[0]
        c1, order = chunks(pc[1])
        for k in order:
            sub, _ = chunks(c1[k])
            nm = R(sub[0]).sz()
            pverts, pedges = load_graph_vertices(sub[1])
            pts = []
            for pid, pdata in pverts:
                pr = R(pdata)
                pts.append({"i": struct.unpack_from("<I", pid, 0)[0], "name": pr.sz(), "pos": pr.vec(), "flags": pr.u32(),
                            "lv": pr.u32(), "gv": pr.u16()})
            lvl = gvs[pts[0]["gv"]]["level"] if pts and pts[0]["gv"] < len(gvs) else "?"
            paths[nm] = {"level": lvl, "points": pts, "links": [(a, b) for a, b, _ in pedges]}
    (out / "paths.json").write_text(json.dumps(paths, indent=0, ensure_ascii=False), encoding="utf-8")
    print("header ver", hv, "objects", len(objs), "paths", len(paths), "gvs", nv, "levels", levels)


main()

"""portal-mod engine patch E22: an NPC falling fast still goes into a floor portal (juggling NPCs in an endless fall).

E8 takes an NPC into a floor portal when its feet are within -0.3..0.4 m of the portal's plane at a look (one a frame).
An NPC's position moves only at its own updates, so falling out of a ceiling portal at 17-20 m/s it moved more than
the 0.7 m window between two looks and went past: in the lab two rounds of the endless fall, then the bandits lay on
the ground. Now each one's feet at the last look are kept, and the plane crossed downwards since then, inside the oval,
counts as well (the crossing point found on the line between the two).
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E22"


def patch(rel, edits):
    p = ENG / rel
    raw = p.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    s = raw.decode("utf-8-sig")
    if MARK in s:
        print("skip (already patched)", rel)
        return
    nl = "\r\n" if "\r\n" in s else "\n"
    for anchor, how, text in edits:
        anchor, text = anchor.replace("\n", nl), text.replace("\n", nl)
        n = s.count(anchor)
        if n != 1:
            raise SystemExit(f"{rel}: anchor found {n} times: {anchor!r}")
        i = s.index(anchor)
        if how == "replace":
            s = s[:i] + text + s[i + len(anchor):]
        else:
            at = i + len(anchor) if how == "after" else i
            s = s[:at] + text + s[at:]
    p.write_bytes((b"\xef\xbb\xbf" if bom else b"") + s.encode("utf-8"))
    print("patched", rel)



patch("xrGame/Level.cpp", [
    ("    static xr_map<u16, u32> cooldown; // object id -> time before which it may not travel again\n", "after",
     "    // portal-mod E22: each one's feet at its last two looks (falling fast it moves up to a metre between them)\n"
     "    struct Feet\n"
     "    {\n"
     "        Fvector prev, cur;\n"
     "        u32 frame{}, t_prev{}, t_cur{};\n"
     "    };\n"
     "    static xr_map<u16, Feet> feet_seen;\n"),
    ("            const Fvector feet = m->Position();\n", "after",
     "            Feet& fs = feet_seen[m->ID()]; // portal-mod E22\n"
     "            if (fs.frame == 0)\n"
     "                fs.prev = fs.cur = feet, fs.t_prev = fs.t_cur = now;\n"
     "            else if (fs.frame != Device.dwFrame)\n"
     "                fs.prev = fs.cur, fs.t_prev = fs.t_cur, fs.cur = feet, fs.t_cur = now;\n"
     "            fs.frame = Device.dwFrame;\n"),
    ("                if (d < -0.3f || d > 0.4f || x * x + y * y > 0.75f * 0.75f)\n                    continue;\n", "replace",
     "                bool in = d >= -0.3f && d <= 0.4f && x * x + y * y <= 0.75f * 0.75f;\n"
     "                if (!in && d < 0.f && now - fs.t_prev < 600)\n"
     "                {\n"
     "                    // portal-mod E22: the plane crossed downwards since the last look, inside the oval\n"
     "                    Fvector q0;\n"
     "                    q0.sub(fs.prev, A.c);\n"
     "                    const float d0 = q0.dotproduct(A.n);\n"
     "                    if (d0 > 0.f)\n"
     "                    {\n"
     "                        Fvector qc;\n"
     "                        qc.lerp(q0, q, d0 / (d0 - d));\n"
     "                        const float xc = qc.dotproduct(A.r) / A.hw, yc = qc.dotproduct(A.u) / A.hh;\n"
     "                        in = xc * xc + yc * yc <= 0.75f * 0.75f;\n"
     "                    }\n"
     "                }\n"
     "                if (!in)\n"
     "                    continue;\n"),
    ("            cooldown[m->ID()] = now + 400;\n", "after",
     "            fs.prev = fs.cur = out; // portal-mod E22: the next look starts from the exit\n"
     "            fs.t_prev = fs.t_cur = now;\n"),
])

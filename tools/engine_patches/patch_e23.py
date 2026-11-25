"""portal-mod engine patch E23: an NPC's pause after a portal is only for the portal it came out of.

E8 kept an NPC out of every portal for 400 ms after it went through one (no ping-pong between the two). Out of a
ceiling portal 9 m over a floor one at 16 m/s it is back at the floor portal in under 0.4 s: it was skipped, hit the
ground at 20 m/s and died - the endless fall stopped after two rounds (lab, juggling bandits). The pause now keeps it
out of the exit portal only; the other one takes it at once.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E23"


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
     "    static xr_map<u16, int> came_out; // portal-mod E23: object id -> the portal it last came out of\n"),
    ("            if (cd != cooldown.end() && cd->second > now)\n                continue;\n", "replace",
     "            if (cd != cooldown.end() && cd->second > now && came_out[m->ID()] == i) // portal-mod E23: only that one\n"
     "                continue;\n"),
    ("            cooldown[m->ID()] = now + 400;\n", "after",
     "            came_out[m->ID()] = 1 - i; // portal-mod E23\n"),
])

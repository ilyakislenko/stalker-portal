"""portal-mod engine patch E32: a physic object whose model has no startup cycle stands in its bind pose instead of
killing the game (the T-800 video, 2026-11-17).

The aftermath at Agroprom (user: "the military lying in a heap, the blown-up helicopters burning next to them") needs
burnt Mi-24 wrecks: the game's own physics\\vehicles\\mi24\\veh_mi24_u_01_fire is an animated model, and a script-spawned
physic_object plays its startup animation "$editor" (the default the script cannot change: cse_visual's
startup_animation is not exported) - CPhysicObject::RunStartupAnim -> PlayCycle -> FATAL "can't find cycle".
Now a missing cycle is logged and nothing is played (the wreck keeps its bind pose).
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E32"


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


patch("xrGame/PhysicObject.cpp", [
    ("""            R_ASSERT2(*visual->startup_animation, "no startup animation");
            PKinematicsAnimated->PlayCycle(*visual->startup_animation);
""", "replace",
     """            R_ASSERT2(*visual->startup_animation, "no startup animation");
            // portal-mod E32: a model without that cycle stands in its bind pose (a script-spawned wreck: "$editor")
            const MotionID m = PKinematicsAnimated->ID_Cycle_Safe(visual->startup_animation);
            if (m.valid())
                PKinematicsAnimated->PlayCycle(m);
            else
                Msg("~ portal-mod E32: [%s] has no cycle [%s] - bind pose", cName().c_str(), visual->startup_animation.c_str());
"""),
])

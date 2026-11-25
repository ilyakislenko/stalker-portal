"""portal-mod engine patch E28: a scene's camera is not the gun (the T-800 video, 2026-11-16).

CActor::g_fireParams takes the shot's origin and direction from the actor's camera manager - with E21's scene camera
on (level.cine_cam), that is the scene camera: every shot fired under a cine camera left from the camera, along its
look (the Seriy clip: the robot "fired into the boxes" - the bullets came from the over-shoulder camera 2.3 m behind
it; an RPG rocket fired under a wide camera left from that camera). With the scene camera on, the shot now leaves
from the actor's own first-person camera (its eyes, its yaw and pitch), as it would without the scene camera.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E28"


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



NL = chr(10)
patch("xrGame/Actor_Weapon.cpp", [
    ('#include "WeaponBinoculars.h"', "after", NL + '#include "portal_mod.h" // portal-mod E28' + NL + '#include "../xr_3da/CameraBase.h" // portal-mod E28'),
    ("""    fire_dir = Cameras().Direction();
    fire_pos = Cameras().Position();
""", "after",
     """    if (portal_mod::cine && cam_Active()) // portal-mod E28: a scene camera on - the shot leaves from the actor's own eyes
    {
        fire_dir = cam_Active()->Direction();
        fire_pos = cam_Active()->Position();
    }
"""),
])

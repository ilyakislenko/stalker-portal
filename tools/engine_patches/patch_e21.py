"""portal-mod engine patch E21: a scene's camera set from a script every frame - cinematic shots of the player from outside.

level.cine_cam(pos, dir, fov) puts the view at pos looking along dir (fov in degrees, 0: the game's own) until
level.cine_cam_off(); level.cine_cam_on() tells whether it is on. It is an absolute camera effector on the actor's
camera manager, applied after every other one (as the .anm cameras of add_cam_effector2), so the player's own camera
keeps running under it: the eye and the look are the first-person ones (actor_camera(0).position/.direction - the
portals' travel goes by them), only the picture is from the scene's camera. While it is on the player's model is drawn
(first person hides it). demo_record flies a camera by hand; this one follows the player wherever a scene sends them.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E21"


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


patch("xrGame/portal_mod.h", [
    ("// portal-mod E10: roll added to the first-person camera (radians), set from Lua (level.portal_view_roll)\n",
     "before",
     "// portal-mod E21: a scene's camera is on (level.cine_cam): the picture is from it, the player's model is drawn\n"
     "inline bool cine = false;\n\n"),
])

patch("xrGame/level_script.cpp", [
    ("void remove_cam_effector(int id) { Actor()->Cameras().RemoveCamEffector((ECamEffectorType)id); }\n", "after",
     "\n"
     "// portal-mod E21: a scene's camera, set from a script every frame; absolute and applied last (AbsolutePositioning\n"
     "// puts it at the front of the list, processed last); it drops out by itself once level.cine_cam_off() is called\n"
     "static Fvector pm_cine_p{}, pm_cine_d{0.f, 0.f, 1.f};\n"
     "static float pm_cine_fov{};\n"
     "constexpr int PM_CINE_EFFECTOR = 8642;\n"
     "class CPortalCineCam : public CEffectorCam\n"
     "{\n"
     "public:\n"
     "    CPortalCineCam() : CEffectorCam((ECamEffectorType)PM_CINE_EFFECTOR, 1.e9f) { SetHudAffect(false); }\n"
     "    BOOL ProcessCam(SCamEffectorInfo& info) override\n"
     "    {\n"
     "        if (!portal_mod::cine)\n"
     "            return FALSE;\n"
     "        info.p = pm_cine_p;\n"
     "        info.d = pm_cine_d;\n"
     "        info.n.set(0.f, 1.f, 0.f);\n"
     "        if (_abs(pm_cine_d.y) > 0.99f)\n"
     "            info.n.set(0.f, 0.f, 1.f);\n"
     "        if (pm_cine_fov > 0.f)\n"
     "            info.fFov = pm_cine_fov;\n"
     "        return TRUE;\n"
     "    }\n"
     "    bool AbsolutePositioning() override { return true; }\n"
     "};\n"
     "static void cine_cam(Fvector p, Fvector d, float fov)\n"
     "{\n"
     "    pm_cine_p = p;\n"
     "    pm_cine_d = d;\n"
     "    pm_cine_d.normalize_safe();\n"
     "    pm_cine_fov = fov;\n"
     "    portal_mod::cine = true;\n"
     "    if (Actor() && !Actor()->Cameras().GetCamEffector((ECamEffectorType)PM_CINE_EFFECTOR))\n"
     "        Actor()->Cameras().AddCamEffector(xr_new<CPortalCineCam>()); // deferred: added twice, the second replaces the first\n"
     "}\n"
     "static void cine_cam_off() { portal_mod::cine = false; }\n"
     "static bool cine_cam_on() { return portal_mod::cine; }\n"),
    ("def(\"portal_fly_actor\", &portal_fly_actor),", "after",
     "\n            def(\"cine_cam\", &cine_cam), def(\"cine_cam_off\", &cine_cam_off), def(\"cine_cam_on\", &cine_cam_on), // portal-mod E21"),
])

patch("xrGame/Actor.cpp", [
    ("    setVisible(!character_physics_support()->IsRemoved() && !hud_view);\n", "replace",
     "    setVisible(!character_physics_support()->IsRemoved() && (!hud_view || portal_mod::cine)); // portal-mod E21: a scene's camera shows the player\n"),
    ("#include \"stdafx.h\"\n", "after", "#include \"portal_mod.h\" // portal-mod E21\n"),
])

patch("xrGame/HUDManager.cpp", [
    ("#include \"HUDManager.h\"\n", "after", "#include \"portal_mod.h\" // portal-mod E21\n"),
    # the gun in hands is drawn at the player's eye: not in a picture from a scene's camera
    ("    if (A && (!A->HUDview() || !A->g_Alive()))\n", "replace",
     "    if (A && (!A->HUDview() || !A->g_Alive() || portal_mod::cine)) // portal-mod E21: no gun in hands from a scene's camera\n"),
    # the model is in the scene then (Actor.cpp) and casts its shadow itself
    ("    if (A->active_cam() != eacFirstEye)\n        return;\n", "replace",
     "    if (A->active_cam() != eacFirstEye || portal_mod::cine) // portal-mod E21: the model is in the scene, it casts its own\n        return;\n"),
])

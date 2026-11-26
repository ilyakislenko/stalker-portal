r"""portal-mod engine patch E74: a reboot instead of the player's death (the T-800 machinima, 2026-11-26: "when the
actor's health hits zero he collapses, the screen goes dark, a boot sequence plays on the HUD, the world treats him as
dead - enemies stop shooting, some walk up to the body - and after 8-15 s he gets back up with part of his health;
limited, one charge that comes back after some minutes, otherwise a real death; it must survive a save/load").
  - xrGame/portal_mod_reboot.cpp, .h (new, from tools/engine_patches/e74/): the reboot's state, its timeline, the camera
    (the fall onto his side, lying, getting up like a machine) and the picture (red flash, black, the red machine vision)
    as the actor's camera and post-process effectors, the charges and their recharge, config\portal_mod\pm_reboot.ltx,
    the My Mods switch ("reboot" in mod_manager.ltx), level.pm_reboot_*.
  - xrGame/Entity.cpp: CEntity::KillEntity asks portal_mod_reboot::intercept first - the actor with a charge left is
    not killed (no GE_DIE): his health stays 0, so the world takes him for dead.
  - xrGame/Actor.cpp: CActor::UpdateCL runs portal_mod_reboot::update every frame.
  - xrGame/console_commands.cpp: the save command saves a rebooting actor (it refuses a dead one).
  - xrGame/ui/UIMMShniaga.cpp: the main menu of a rebooting actor is the living one's (Save, Return to game).
  - xrGame/script_game_object_use.cpp: db.actor:alive() is true for a rebooting actor (the scripts' menus: Esc
    returns to the game, the save dialog).
  - xrGame/CharacterPhysicsSupport.cpp: no ragdoll for the rebooting actor - in_UpdateCL turns an entity with no
    health into one and destroys its capsule, in_Hit does it on a killing hit, SpawnInitPhysics for one spawning dead
    (a save made mid-reboot): stood up with no capsule he was stuck where he fell (E74b).
  - xrGame/level_script.cpp: CLevel::script_register calls portal_mod_reboot::script_register.
  - xrGame/xrGame.vcxproj: the new file.
python -I tools/engine_patches/patch_e74.py
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
HERE = Path(__file__).resolve().parent
SRC = HERE / "e74"
MARK = "portal-mod E74"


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


def copy_module():
    for name in ("portal_mod_reboot.h", "portal_mod_reboot.cpp"):
        text = (SRC / name).read_text(encoding="utf-8")
        for ln, line in enumerate(text.splitlines(), 1):
            if any(ord(c) > 127 for c in line):
                raise SystemExit(f"{name}:{ln}: non-ASCII")
        new = text.replace("\r\n", "\n").replace("\n", "\r\n").encode("ascii")
        dst = ENG / "xrGame" / name
        if not dst.exists() or dst.read_bytes() != new:
            dst.write_bytes(new)
            print("copied", dst.relative_to(ENG))
        else:
            print("same", dst.relative_to(ENG))


INC = '#include "portal_mod_reboot.h" // portal-mod E74: a reboot instead of the death\n'


def main():
    copy_module()
    patch(r"xrGame\Entity.cpp", [
        ('#include "stdafx.h"\n', "after", INC),
        ("void CEntity::KillEntity(u16 whoID)\n{\n", "after",
         "    if (portal_mod_reboot::intercept(this, whoID)) // portal-mod E74: the actor with a charge left reboots instead\n"
         "        return;\n"),
    ])
    patch(r"xrGame\Actor.cpp", [
        ('#include "stdafx.h"\n', "after", INC),
        ("void CActor::UpdateCL()\n{\n", "after",
         "    portal_mod_reboot::update(this); // portal-mod E74: a reboot instead of the death\n"),
    ])
    patch(r"xrGame\console_commands.cpp", [
        ('#include "stdafx.h"\n', "after", INC),
        ("        if (!g_actor || !Actor()->g_Alive())\n"
         "        {\n"
         '            Msg("cannot make saved game because actor is dead :(");\n', "replace",
         "        if (!g_actor || (!Actor()->g_Alive() && !portal_mod_reboot::active())) // portal-mod E74: saved mid-reboot\n"
         "        {\n"
         '            Msg("cannot make saved game because actor is dead :(");\n'),
    ])
    patch(r"xrGame\ui\UIMMShniaga.cpp", [
        ('#include "../Actor.h"\n', "after", '#include "../portal_mod_reboot.h" // portal-mod E74\n'),
        ("        if (Actor() && !Actor()->g_Alive())\n", "replace",
         "        if (Actor() && !Actor()->g_Alive() && !portal_mod_reboot::active()) // portal-mod E74: rebooting is not dead\n"),
    ])
    patch(r"xrGame\script_game_object_use.cpp", [
        ('#include "stdafx.h"\n', "after", INC),
        ("    return (!!entity->g_Alive());\n", "replace",
         "    return (!!entity->g_Alive() || portal_mod_reboot::script_alive(entity)); // portal-mod E74: rebooting = alive to scripts\n"),
    ])
    patch(r"xrGame\CharacterPhysicsSupport.cpp", [
        ('#include "stdafx.h"\n', "after", INC),
        ("    else if (!m_EntityAlife.g_Alive() && !m_EntityAlife.use_simplified_visual())\n", "replace",
         "    else if (!m_EntityAlife.g_Alive() && !m_EntityAlife.use_simplified_visual() &&\n"
         "             !portal_mod_reboot::keeps_capsule(&m_EntityAlife)) // portal-mod E74: no ragdoll while he reboots\n"),
        ("void CCharacterPhysicsSupport::in_Hit(SHit& H, bool is_killing)\n{\n", "after",
         "    if (portal_mod_reboot::keeps_capsule(&m_EntityAlife)) // portal-mod E74: a hit on the rebooting body neither kills nor ragdolls it\n"
         "        return;\n"),
        ("    // if(!m_physics_skeleton)CreateSkeleton(m_physics_skeleton);\n\n    if (m_EntityAlife.g_Alive())\n", "replace",
         "    // if(!m_physics_skeleton)CreateSkeleton(m_physics_skeleton);\n\n"
         "    if (m_EntityAlife.g_Alive() || portal_mod_reboot::spawns_down(&m_EntityAlife)) // portal-mod E74: loaded mid-reboot - his capsule\n"),
    ])
    patch(r"xrGame\level_script.cpp", [
        ('#include "stdafx.h"\n', "after", INC),
        ('    module(L)[def("command_line", &command_line)];\n', "after",
         "    portal_mod_reboot::script_register(L); // portal-mod E74: level.pm_reboot_*\n"),
    ])
    patch(r"xrGame\xrGame.vcxproj", [
        ('    <ClCompile Include="portal_mod_replay.cpp" /><!-- portal-mod E53 -->\n', "after",
         '    <ClCompile Include="portal_mod_reboot.cpp" /><!-- portal-mod E74 -->\n'),
    ])


if __name__ == "__main__":
    main()

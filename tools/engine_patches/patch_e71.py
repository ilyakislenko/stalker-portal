r"""portal-mod engine patch E71: NPC wounds by body part (the T-800 series, 2026-11-26: a leg hit makes a stalker limp, a
badly hurt leg puts him down to crawl and sit wounded, an arm hit makes him drop his weapon, a heavily wounded one may
give up; wounded ones call for help and their comrades react; damage stays as it was, only the reactions are new).
  - xrGame/portal_mod_wounds.cpp, .h (new, from tools/engine_patches/e71/): each fire wound put down to the part it hit
    (by the bone's name) as the health it took; a limp, a fall and an arm hit as events for scripts\pm_wounds.script
    (level.pm_wound_events), which decides the rest and sets surrender back (level.pm_wound_set); the limp is SoC's
    own "dmg_norm_" locomotion (body state 2 of the stalker's animation data, loaded and never used by the game); a
    "crawl" flag plays walk_fwd_crawl_0 (SoC's unused hunched creep, a walk's height) as a global animation for a
    script that sets it - pm_wounds.script does not (a stalker down sits wounded where he is);
    level.pm_wound_alert puts a shooter into a comrade's memory.
    My Mods switch "npc_wounds" (mod_manager.ltx when a level is first used, level.pm_wounds_switch).
  - ai/stalker/ai_stalker_fire.cpp: CAI_Stalker::Hit - the health before inherited::Hit, the module after it; a new
    reaction plays the game's critical-hit animation for that part when CAI_Stalker allows one.
  - stalker_animation_manager_impl.h: body_state() - state 2 (dmg_norm_) for a limping stalker standing.
  - stalker_animation_global.cpp: assign_global_animation() - the crawl first.
  - stalker_movement_manager.cpp: speed() and parse_velocity_mask() - a limp's and a crawl's speed.
  - stalker_animation_data_storage.cpp: dmg_norm_ sets the OMF lacks filled from norm_ (the torso code indexes its
    vectors without a check).
  - level_script.cpp: pm_wounds_script_register(L). xrGame.vcxproj: the new file.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
HERE = Path(__file__).resolve().parent
SRC = HERE / "e71"
MARK = "portal-mod E71"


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


def copy_files():
    for name in ("portal_mod_wounds.h", "portal_mod_wounds.cpp"):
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


def main():
    copy_files()
    patch(r"xrGame\ai\stalker\ai_stalker_fire.cpp", [
        ('#include "../../holder_custom.h"\n', "after",
         '#include "../../portal_mod_wounds.h" // portal-mod E71: NPC wounds by body part\n'),
        ("    inherited::Hit(&HDS);\n}\n\nvoid CAI_Stalker::HitSignal", "replace",
         "    const float pm_health0 = conditions().GetHealth(); // portal-mod E71\n"
         "    inherited::Hit(&HDS);\n"
         "    // portal-mod E71: NPC wounds by body part (portal_mod_wounds.cpp); a new limp, fall or arm hit plays the game's own\n"
         "    // critical-hit animation for that part when it can (standing, in combat, a weapon in hand)\n"
         "    const int pm_wound = portal_mod_wounds::on_hit(this, HDS, pm_health0);\n"
         "    if (pm_wound >= 0 && g_Alive() && !critically_wounded() && critical_wound_external_conditions_suitable())\n"
         "    {\n"
         "        m_critical_wound_type = u32(pm_wound);\n"
         "        critical_wounded_state_start();\n"
         "    }\n"
         "}\n\nvoid CAI_Stalker::HitSignal"),
    ])
    patch(r"xrGame\stalker_animation_manager_impl.h", [
        ('#include "CharacterPhysicsSupport.h"\n', "after",
         '#include "portal_mod_wounds.h" // portal-mod E71: the limp (dmg_norm_)\n'),
        ("IC CStalkerAnimationManager::EBodyState CStalkerAnimationManager::body_state() const { return (object().movement().body_state()); }",
         "replace",
         "// portal-mod E71: a limping stalker standing walks, runs and stands on SoC's own dmg_norm_ set (state 2)\n"
         "IC CStalkerAnimationManager::EBodyState CStalkerAnimationManager::body_state() const\n"
         "{\n"
         "    const EBodyState state = object().movement().body_state();\n"
         "    return ((state == MonsterSpace::eBodyStateStand && portal_mod_wounds::limping(&object())) ? EBodyState(2) : state);\n"
         "}"),
    ])
    patch(r"xrGame\stalker_animation_global.cpp", [
        ("MotionID CStalkerAnimationManager::assign_global_animation()\n{\n", "after",
         "    // portal-mod E71: the crawl of a stalker down with a hurt leg (walk_fwd_crawl_0 over the whole body)\n"
         "    if (const MotionID pm_crawl = portal_mod_wounds::global_anim(&object(), !fis_zero(object().movement().speed(object().character_physics_support()->movement()))))\n"
         "        return (pm_crawl);\n\n"),
    ])
    patch(r"xrGame\stalker_movement_manager.cpp", [
        ('#include "stalker_velocity_collection.h"\n', "after",  # (not after the DEBUG-only includes)
         '#include "portal_mod_wounds.h" // portal-mod E71: a limp\'s and a crawl\'s speed\n'),
        ("    return (m_velocities->velocity(mental_state(), body_state(), movement_type(), movement_direction));", "replace",
         "    return (portal_mod_wounds::speed(&object(), m_velocities->velocity(mental_state(), body_state(), movement_type(), movement_direction))); // portal-mod E71"),
        ("    object().m_fCurSpeed = current_velocity.linear_velocity;\n    m_body.speed = current_velocity.real_angular_velocity;", "replace",
         "    object().m_fCurSpeed = portal_mod_wounds::speed(&object(), current_velocity.linear_velocity); // portal-mod E71\n"
         "    m_body.speed = current_velocity.real_angular_velocity;"),
    ])
    patch(r"xrGame\stalker_animation_data_storage.cpp", [
        ('#include "object_broker.h"\n', "after",
         '#include "portal_mod_wounds.h" // portal-mod E71\n'),
        ("    m_objects.push_back(std::make_pair(skeleton_animated, xr_new<CStalkerAnimationData>(skeleton_animated)));\n", "after",
         "    portal_mod_wounds::fill_dmg(m_objects.back().second); // portal-mod E71: the limp's sets the OMF lacks\n"),
    ])
    patch(r"xrGame\level_script.cpp", [
        ('#include "portal_mod_destruct.h" // portal-mod E54\n', "after",
         '#include "portal_mod_wounds.h" // portal-mod E71: NPC wounds by body part\n'),
        ("void CLevel::script_register(lua_State* L)\n{\n", "after",
         "    pm_wounds_script_register(L); // portal-mod E71: level.pm_wound_*\n"),
    ])
    patch(r"xrGame\xrGame.vcxproj", [
        ('    <ClCompile Include="portal_mod_destruct.cpp" /><!-- portal-mod E54 -->\n', "after",
         '    <ClCompile Include="portal_mod_wounds.cpp" /><!-- portal-mod E71 -->\n'),
    ])


if __name__ == "__main__":
    main()

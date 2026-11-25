r"""portal-mod engine patch E75: lights break (task 2026-11-26: "shooting a lamp breaks it: the light goes out, glass and
sparks fly, a brutal sound, it stays broken in saves; an NPC's head torch breaks when a bullet hits it; the player's own
headlamp can be broken by enemy fire").
  - xrGame/portal_mod_lights.cpp, .h (from tools/engine_patches/e75/): the level's hanging lamps (with a model or bare
    lights in the level's lamps), NPCs' head torches and the player's torch; config\portal_mod\pm_lights.ltx;
    level.lights_* (registered by pm_lights_script_register, one line in CLevel::script_register).
  - xrGame/Level_Bullet_Manager.cpp: CommitRenderSet lists the bulbs and torches for the bullets' thread (snapshot),
    CalcBullet cuts a step at a lit head torch and reports each step flown (bullet_step, torch_reached), CommitEvents
    takes what they broke (commit).
  - xrGame/Level_bullet_manager_firetrace.cpp: DynamicObjectHit tells it of a round in a creature (dynamic_hit: the
    player's torch, an NPC's torch next to the hit).
  - xrGame/HangingLamp.h/.cpp: the module is its friend (light, bone, health); TurnOn refuses a broken lamp; Hit reports
    a lamp the game's own hit killed.
  - xrGame/Torch.cpp: CTorch::Switch asks the module what really happens (a broken torch stays dark; the player's
    damaged one is repaired out of fire).
  - Layers/xrRender/Light_DB.cpp: portal_mod_hemi_set - the level's hemi lights (build_lights) near a broken lamp off.
  - xrGame/Level.cpp (E75c): CLevel::~CLevel lets its sounds and flashes go after the bullet manager (a static's
    ref_sounds destroyed after the sound engine crashed the game at exit).
  - xrGame/xrGame.vcxproj: the new file.
Each shared file gets its own marked lines only; anchors are lines nobody else's patch changes.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
HERE = Path(__file__).resolve().parent
SRC = HERE / "e75"
MARK = "portal-mod E75"


def patch(rel, edits, mark=MARK):
    p = ENG / rel
    raw = p.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    s = raw.decode("utf-8-sig")
    if mark in s:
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
    for name in ("portal_mod_lights.h", "portal_mod_lights.cpp"):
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


CALC_TORCH = """    // portal-mod E75: a lit head torch on the way takes the round (the step stops there; not through a portal beyond it)
    int pm_torch = -1;
    const Fvector pm_from = bullet->pos;
    {
        const float pm_r = portal_mod_lights::torch_clip(bullet, bullet->pos, bullet->dir, range, pm_torch);
        if (pm_torch >= 0)
        {
            range = pm_r;
            portal_in = -1;
        }
    }

"""

CALC_STEP = """    { // portal-mod E75: the step flown passes a bulb or ends in the level at a lamp's fixture; a torch took the round
        const bool pm_stop = result && bullet_data.bStopTracing;
        const collide::rq_result* pm_last = pm_stop ? rq_storage.r_begin() + rq_storage.r_count() - 1 : nullptr;
        portal_mod_lights::bullet_step(bullet, pm_from, cur_dir, pm_stop ? pm_last->range : range, pm_stop && !pm_last->O);
        if (pm_torch >= 0 && !pm_stop)
        {
            Fvector pm_at;
            pm_at.mad(pm_from, cur_dir, range);
            portal_mod_lights::torch_reached(bullet, pm_torch, pm_at, cur_dir);
            bullet->pos = pm_at;
            bullet->fly_dist += range;
            return false;
        }
    }
"""

HEMI = """// portal-mod E75: the level's hemi lights (build_lights: they light dynamic objects) within r of p on or off - a broken
// lamp's go out with it (xrGame/portal_mod_lights.cpp); how many changed
u32 portal_mod_hemi_set(const Fvector& p, float r, bool on)
{
    u32 n = 0;
    for (ref_light& R : RImplementation.Lights.v_hemi)
    {
        light* L = static_cast<light*>(R._get());
        if (L && L->position.distance_to(p) <= r && L->get_active() != on)
        {
            L->set_active(on);
            ++n;
        }
    }
    return n;
}

"""


def main():
    copy_module()
    patch(r"xrGame\Level_Bullet_Manager.cpp", [
        ('#include "portal_mod_destruct.h" // portal-mod E54\n', "after",
         '#include "portal_mod_lights.h" // portal-mod E75: lights break\n'),
        ("    BOOL result = FALSE;\n    if (range > EPS_L)\n    {\n        collide::ray_defs RD(bullet->pos, bullet->dir, range, CDB::OPT_CULL, collide::rqtBoth);\n",
         "before", CALC_TORCH),
        ("    if (result && bullet_data.bStopTracing)\n    {\n        range = (rq_storage.r_begin() + rq_storage.r_count() - 1)->range;\n    }\n",
         "before", CALC_STEP),
        ("void CBulletManager::CommitRenderSet() // @ the end of frame\n{\n    m_BulletsRendered = m_Bullets;\n", "after",
         "    portal_mod_lights::snapshot(); // portal-mod E75: the bulbs and torches the bullets' thread tests\n"),
        ("    m_Events.clear();\n\n    if (m_Bullets.empty())\n        m_dwTimeRemainder = 0;\n", "after",
         "\n    portal_mod_lights::commit(); // portal-mod E75: what the bullets broke, the player's torch\n"),
    ])
    patch(r"xrGame\Level_bullet_manager_firetrace.cpp", [
        ('#include "portal_mod_destruct.h" // portal-mod E54\n', "after",
         '#include "portal_mod_lights.h" // portal-mod E75\n'),
        ("void CBulletManager::DynamicObjectHit(CBulletManager::_event& E)\n{\n", "after",
         "    portal_mod_lights::dynamic_hit(E.R.O, (u16)E.R.element, E.point, E.bullet.dir, E.bullet.parent_id, E.bullet.weapon_id); // portal-mod E75\n"),
    ])
    patch(r"xrGame\HangingLamp.h", [
        ("    typedef CPhysicsShellHolder inherited;\n", "after",
         "    friend struct portal_mod_lamp_access; // portal-mod E75: lights break (portal_mod_lights.cpp)\n"),
    ])
    patch(r"xrGame\HangingLamp.cpp", [
        ('#include "script_game_object.h"\n', "after", '#include "portal_mod_lights.h" // portal-mod E75\n'),
        ("void CHangingLamp::TurnOn()\n{\n", "after",
         "    if (portal_mod_lights::lamp_turn_on_blocked(this)) // portal-mod E75: a broken lamp stays dark\n        return;\n"),
        ("    if (bWasAlive && (!Alive()))\n        TurnOff();\n", "after",
         "    portal_mod_lights::lamp_hit(this, pHDS, bWasAlive); // portal-mod E75: glass, sparks, kept in saves\n"),
    ])
    patch(r"xrGame\Torch.cpp", [
        ('#include "HUDTarget.h"\n', "after", '#include "portal_mod_lights.h" // portal-mod E75\n'),
        ("void CTorch::Switch(bool light_on)\n{\n", "after",
         "    light_on = portal_mod_lights::torch_switch(this, light_on); // portal-mod E75: a broken torch stays dark\n"),
    ])
    patch(r"Layers\xrRender\Light_DB.cpp", [
        ("light* CLight_DB::Create()\n", "before", HEMI),
    ])
    patch(r"xrGame\level_script.cpp", [
        ("void CLevel::script_register(lua_State* L)\n{\n", "replace",
         "void pm_lights_script_register(lua_State* L); // portal-mod E75: level.lights_* (portal_mod_lights.cpp)\n"
         "void CLevel::script_register(lua_State* L)\n{\n    pm_lights_script_register(L); // portal-mod E75\n"),
    ])
    patch(r"xrGame\Level.cpp", [
        ('#include "portal_mod_destruct.h" // portal-mod E54\n', "after",
         '#include "portal_mod_lights.h" // portal-mod E75c\n'),
        ("    xr_delete(m_pBulletManager);\n", "after",
         "    portal_mod_lights::shutdown(); // portal-mod E75c: its sounds and flashes go with the level (a static's sounds died after the sound engine at exit)\n"),
    ])
    patch(r"xrGame\xrGame.vcxproj", [
        ('    <ClCompile Include="portal_mod_trees.cpp" /><!-- portal-mod E58 -->\n', "after",
         '    <ClCompile Include="portal_mod_lights.cpp" /><!-- portal-mod E75 -->\n'),
    ])


if __name__ == "__main__":
    main()

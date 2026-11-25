r"""portal-mod engine patch E55: the switches in My Mods reach the engine (the user, 2026-11-25: every feature the
sessions added switched on and off in the main menu's My Mods window, a switched-off one only stops acting).
The scripts' side of a feature stops in Lua (mod_manager.enabled); what lives in the engine is switched here:
  heli      (E44, E47, E50)  no getting into a Mi-24 (no "Сесть в вертолёт" tip, F does nothing); a player seated in one
                             is put out - in the air onto the ground 12 m off the hull, at rest (with nobody at the
                             controls it comes down by itself)
  vehicles  (E46, E51)       no getting into a car or the motorbike; a player seated in one gets out (CActor::detach_Vehicle;
                             scripts\pm_car.script's on_detach puts him down clear of it)
  replay    (E53)            Insert / Home / End do nothing, nothing is recorded (the ring let go, a recording in progress
                             saved as a take), an open replay closes
  destruct  (E54)            no chips, holes, damage to a building's pieces, blasts or demolition; the solver stands
                             (nothing more gives way); pieces already falling land as they are, crushing no one and
                             breaking up on nothing; what was destroyed stays as it lies (and in the save)
The new header xrGame/portal_mod_features.h (from tools/engine_patches/e55/) holds the switches. They are read from
$app_data_root$\\mod_manager.ltx (written by the window) when a level is made (CLevel::CLevel), and set by
mod_manager.script through level.pm_feature_set(name, on) at a level's start and on Apply; level.pm_feature(name) reads
one. The check for a seated player runs each frame in CActor::UpdateCL (a save loaded in a vehicle switched off).
For the lab: level.pm_use_holder(id) - the player uses that car or helicopter as F does (in; seated: out).
Files: xrGame/portal_mod_features.h (new), level_script.cpp, Level.cpp, Actor.cpp, ActorInput.cpp,
portal_mod_replay.cpp, portal_mod_destruct.cpp.
"""
import shutil
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
HERE = Path(__file__).resolve().parent
MARK = "portal-mod E55"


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


INC = '#include "portal_mod_features.h" // portal-mod E55: My Mods\' switches\n'

LS_FUNCS = r'''// portal-mod E55: My Mods' switches for the engine's side of a feature (portal_mod_features.h)
namespace portal_mod_feat
{
static const char* const NAME[count] = {"heli", "vehicles", "replay", "destruct"};
static int index(LPCSTR name)
{
    for (int i = 0; i < count; ++i)
        if (name && !xr_strcmp(name, NAME[i]))
            return i;
    return -1;
}

// $app_data_root$\mod_manager.ltx: "name = 1" lines (0 off); written by the window with Lua's io, so read from the disk
// (the file system's index may not know it yet). No file: as they are (on).
void load()
{
    string_path fn;
    FS.update_path(fn, "$app_data_root$", "mod_manager.ltx");
    FILE* f = nullptr;
    if (fopen_s(&f, fn, "r") || !f)
        return;
    char line[256];
    while (fgets(line, sizeof(line), f))
    {
        char* eq = strchr(line, '=');
        if (!eq || line[0] == ';' || line[0] == '[')
            continue;
        *eq = 0;
        const int i = index(_Trim(line));
        if (i < 0)
            continue;
        LPSTR v = _Trim(eq + 1);
        on[i] = !xr_strcmp(v, "1") || !_stricmp(v, "on") || !_stricmp(v, "true");
    }
    fclose(f);
    Msg("* E55 My Mods: heli %d, vehicles %d, replay %d, destruct %d", int(on[heli]), int(on[vehicles]), int(on[replay]), int(on[destruct]));
}
} // namespace portal_mod_feat

// the actor's protected use_Holder / use_Helicopter for the switches and the lab (a pointer to member taken through a
// derived class; nothing of this type is ever made)
struct pm_actor_access : public CActor
{
    static bool use(CActor* a, CHolderCustom* h) { return (a->*(&pm_actor_access::use_Holder))(h); }
    static bool heli_out(CActor* a) { return (a->*(&pm_actor_access::use_Helicopter))(nullptr); }
};

bool portal_mod_holder_on(CObject* o)
{
    if (smart_cast<CHelicopter*>(o))
        return portal_mod_feat::enabled(portal_mod_feat::heli);
    if (smart_cast<CCar*>(o))
        return portal_mod_feat::enabled(portal_mod_feat::vehicles);
    return true;
}

void portal_mod_feature_eject(CActor* a)
{
    CHolderCustom* h = a ? a->Holder() : nullptr;
    if (!h)
        return;
    CGameObject* go = smart_cast<CGameObject*>(h);
    if (CHelicopter* heli = smart_cast<CHelicopter*>(go))
    {
        if (portal_mod_feat::enabled(portal_mod_feat::heli))
            return;
        pm_actor_access::heli_out(a); // out beside the cockpit with the hull's velocity (E44)
        // up in the air: down onto the ground 12 m off the hull on the cockpit's side, at rest
        const Fvector c = heli->Position(), p = a->Position();
        Fvector side{p.x - c.x, 0.f, p.z - c.z};
        if (side.magnitude() < 0.1f)
            side.set(1.f, 0.f, 0.f);
        side.normalize();
        const Fvector q{c.x + side.x * 12.f, _max(p.y, c.y) + 1.f, c.z + side.z * 12.f};
        collide::rq_result R;
        if (Level().ObjectSpace.RayPick(q, Fvector{0.f, -1.f, 0.f}, 1000.f, collide::rqtStatic, R, a))
        {
            const Fvector g{q.x, q.y - R.range + 0.05f, q.z};
            if (p.y - g.y > 2.5f)
            {
                a->XFORM().c.set(g);
                a->character_physics_support()->movement()->SetPosition(g);
                a->character_physics_support()->movement()->SetVelocity(Fvector{});
            }
        }
        Msg("* E55 helicopters switched off: the player put out of %s at (%.1f, %.1f, %.1f)", go->cName().c_str(), a->Position().x,
            a->Position().y, a->Position().z);
    }
    else if (smart_cast<CCar*>(go))
    {
        if (portal_mod_feat::enabled(portal_mod_feat::vehicles))
            return;
        a->detach_Vehicle(); // (no room to get out: tried again next frame)
        if (!a->Holder())
            Msg("* E55 vehicles switched off: the player out of %s", go->cName().c_str());
    }
}

static void pm_feature_set(LPCSTR name, bool on)
{
    const int i = portal_mod_feat::index(name);
    if (i < 0)
        return;
    if (portal_mod_feat::on[i] != on)
        Msg("* E55 %s %s", name, on ? "on" : "off");
    portal_mod_feat::on[i] = on;
    if (!on && g_pGameLevel && Actor())
        portal_mod_feature_eject(Actor());
}

static bool pm_feature(LPCSTR name)
{
    const int i = portal_mod_feat::index(name);
    return i < 0 || portal_mod_feat::on[i];
}

// the lab: F on this car or helicopter (in; seated in any: out)
static bool pm_use_holder(u16 id)
{
    CActor* a = Actor();
    if (!a)
        return false;
    if (a->Holder())
        return pm_actor_access::use(a, nullptr);
    CHolderCustom* h = smart_cast<CHolderCustom*>(Level().Objects.net_Find(id));
    return h && pm_actor_access::use(a, h);
}

'''

LS_DEFS = '''            def("pm_feature_set", &pm_feature_set), def("pm_feature", &pm_feature), def("pm_use_holder", &pm_use_holder), // portal-mod E55
'''

REPLAY_ON_FRAME = '''void on_frame()
{
    if (!portal_mod_feat::enabled(portal_mod_feat::replay)) // portal-mod E55: switched off in My Mods
    {
        if (P.open)
            player_close();
        if (R.manual)
            record_stop(); // what was recorded is kept as a take
        if (!R.ring.samples.empty())
            R.clear();
        g_bul_on = false;
        return;
    }
'''


def main():
    dst = ENG / "xrGame" / "portal_mod_features.h"
    shutil.copy2(HERE / "e55" / "portal_mod_features.h", dst)
    print("copied", dst.name)
    D = "portal_mod_feat::enabled(portal_mod_feat::destruct)"
    patch("xrGame/level_script.cpp", [
        ('#include "portal_mod_destruct.h" // portal-mod E54\n', "after", INC + '#include "Car.h"\n#include "helicopter.h"\n'),
        ("void CLevel::script_register(lua_State* L)\n", "before", LS_FUNCS),
        ('            def("destruct_wall_probe", &portal_mod_destruct::lua_wall_probe), // portal-mod E54b\n', "after", LS_DEFS),
    ])
    patch("xrGame/Level.cpp", [
        ('#include "portal_mod_destruct.h" // portal-mod E54\n', "after", INC),
        ("    m_pBulletManager = xr_new<CBulletManager>();\n", "after",
         "    portal_mod_feat::load(); // portal-mod E55: My Mods' switches as the window saved them\n"),
    ])
    patch("xrGame/Actor.cpp", [
        ('#include "helicopter.h" // portal-mod E44\n', "after", INC),
        ("        m_pVehicleWeLookingAt = smart_cast<CHolderCustom*>(RQ.O);\n", "replace",
         "        m_pVehicleWeLookingAt = portal_mod_holder_on(RQ.O) ? smart_cast<CHolderCustom*>(RQ.O) : nullptr; // portal-mod E55: not one switched off\n"),
        ("void CActor::UpdateCL()\n{\n", "after",
         "    if (m_holder)\n        portal_mod_feature_eject(this); // portal-mod E55: a car or a helicopter switched off in My Mods: out\n\n"),
    ])
    patch("xrGame/ActorInput.cpp", [
        ('#include "helicopter.h" // portal-mod E44\n', "after", INC),
        ("        if (smart_cast<CCar*>(holder))\n            b = use_Vehicle(holder);\n"
         "        if (smart_cast<CHelicopter*>(holder)) // portal-mod E44\n            b = use_Helicopter(holder);\n", "replace",
         "        if (!portal_mod_holder_on(smart_cast<CGameObject*>(holder))) // portal-mod E55: switched off in My Mods\n            return false;\n"
         "        if (smart_cast<CCar*>(holder))\n            b = use_Vehicle(holder);\n"
         "        if (smart_cast<CHelicopter*>(holder)) // portal-mod E44\n            b = use_Helicopter(holder);\n"),
    ])
    patch("xrGame/portal_mod_replay.cpp", [
        ('#include "portal_mod_replay.h"\n', "after", INC),
        ("        if (dik != DIK_INSERT && dik != DIK_HOME && dik != DIK_END)\n            return false;\n", "after",
         "        if (!portal_mod_feat::enabled(portal_mod_feat::replay)) // portal-mod E55\n            return false;\n"),
        ("void on_frame()\n{\n", "replace", REPLAY_ON_FRAME),
    ])
    patch("xrGame/portal_mod_destruct.cpp", [
        ('#include "portal_mod_destruct.h"\n', "after", INC),
        ("    if (!C.enabled || b.pm_destruct <= 0.f)\n", "replace",
         f"    if (!C.enabled || !{D} || b.pm_destruct <= 0.f) // portal-mod E55: My Mods\n"),
        ("    if (!S.loaded || !C.enabled || radius <= 0.f)\n", "replace",
         f"    if (!S.loaded || !C.enabled || !{D} || radius <= 0.f) // portal-mod E55\n"),
        ("    if (!S.loaded || !C.enabled)\n        return 0;\n", "replace",
         f"    if (!S.loaded || !C.enabled || !{D}) // portal-mod E55\n        return 0;\n"),
        ("void lua_chips(const Fvector& pos, const Fvector& normal, float damage) { chips_at(", "replace",
         f"void lua_chips(const Fvector& pos, const Fvector& normal, float damage) {{ if ({D}) /* portal-mod E55 */ chips_at("),
        ("        update_islands();\n        if (S.dirty)\n            solve();\n", "replace",
         f"        update_islands();\n        if (S.dirty && {D}) // portal-mod E55: switched off - the solver stands, nothing more gives way\n            solve();\n"),
        ("        crush((int)slot); // E54e\n", "replace",
         f"        if ({D}) // portal-mod E55: switched off - what still falls lands, crushing no one, breaking on nothing\n            crush((int)slot); // E54e\n"),
        ("        if (dv > ((int)I->pieces.size() > C.big_body ? C.imp_dv * 0.5f : C.imp_dv) && I->touched_static) // E54e: a big body half", "replace",
         f"        if ({D} && dv > ((int)I->pieces.size() > C.big_body ? C.imp_dv * 0.5f : C.imp_dv) && I->touched_static) // E54e: a big body half; portal-mod E55: switched off, no break-up"),
    ])


if __name__ == "__main__":
    main()

"""portal-mod engine patch E77: two fixes the night's takes turned up.

1. E27's flame, smoke and shell came from the wrong hand for one frame. With two pistols fired in turn (E27) a shot
   hands the live HUD model to the other hand inside CWeaponMagazined::OnShot (PlayAnimShoot -> player_hud's anim_play
   flips g_hud_dual_swap). The weapon's fire point is cached once a frame (CWeapon::UpdateFireDependencies_internal,
   dwFP_Frame), and OnShot had already read it for the shot's sound: the shell, the flame and the smoke that follow got
   the hand that fired the previous round, and the flame jumped to the right gun a frame later (the replay test's
   hands_02: a right-hand shot's flame on the left gun in the live take's first frame after it). OnShot now drops the
   cache after the animation when alternate fire is on, so all three come from the hand that fired (as WeaponShotgun
   already does for its second barrel). It logs the side the flame came from ("portal-mod E77: the shot's flame ...
   from the left hand"), next to E27's own "shot [...] -> left hand".

2. A stalker's grenade alarm with no thrower: CAI_Stalker::react_on_grenades asked is_relation_enemy() of the
   grenade's parent, which is null for a grenade the alife or a script spawned (the destruction tests' F1s) -
   tfGetRelationType read through it (c0000005, caught by the planner, about 9 per destruct:statics run). No thrower:
   the friendly alarm by distance, as for anyone not an enemy. CEntityAlive::is_relation_enemy and
   CController::is_relation_enemy answer false for null too.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E77"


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


patch("xrGame/WeaponMagazined.cpp", [
    ("""    // Animation
    PlayAnimShoot();
""", "after", """    {
        // portal-mod E77: E27's shot hands the HUD model to the other hand (PlayAnimShoot); the fire point read above for
        // the sound is that frame's cache - drop it, so the shell, the flame and the smoke come from the hand that fired
        extern bool g_hud_dual, g_hud_dual_alt;
        if (g_hud_dual && g_hud_dual_alt && ParentIsActor())
        {
            dwFP_Frame = 0xffffffff;
            if (IsHudModeNow())
            {
                Fvector d;
                d.sub(get_LastFP(), Device.vCameraPosition);
                const float x = d.dotproduct(Device.vCameraRight);
                Msg("portal-mod E77: the shot's flame, smoke and shell from the %s hand (%+.2f m)", x < 0.f ? "left" : "right", x);
            }
        }
    }
"""),
])

patch("xrGame/ai/stalker/ai_stalker_misc.cpp", [
    ("        if (is_relation_enemy(initiator))\n            sound().play(StalkerSpace::eStalkerSoundGrenadeAlarm);",
     "replace",
     "        if (initiator && is_relation_enemy(initiator)) // portal-mod E77: a spawned grenade has no thrower\n"
     "            sound().play(StalkerSpace::eStalkerSoundGrenadeAlarm);"),
])

patch("xrGame/entity_alive.cpp", [
    ("bool CEntityAlive::is_relation_enemy(const CEntityAlive* tpEntityAlive) const\n{\n", "after",
     "    if (!tpEntityAlive) // portal-mod E77: nobody is no enemy\n        return false;\n"),
])

patch("xrGame/ai/monsters/controller/controller.cpp", [
    ("bool CController::is_relation_enemy(const CEntityAlive* tpEntityAlive) const\n{\n", "after",
     "    if (!tpEntityAlive) // portal-mod E77\n        return false;\n"),
])

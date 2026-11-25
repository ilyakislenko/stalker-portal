r"""portal-mod engine patch E70: dual wield split targeting (the T-800 series, 2026-11-26: with a gun in each hand the
right gun shoots where the crosshair is, the left gun locks a second enemy by itself - the nearest one in sight that is
not under the crosshair, or one the player marks - and turns its weapon model toward it within a natural arc; its
rounds go there with the weapon's own spread and recoil).
The left gun's target is picked by scripts\pm_dual_aim.script (honest: only in sight, never through walls; the lock
drops when the target dies or hides, the next one is picked) and handed to the engine by id. The engine:
  - turns the mirrored HUD item (E26/E27: the left arm with its gun) at that target each frame, about a point between
    its hand and its shoulder, within the arc a real left arm has (65 deg out, 22 in across the body, 40 up, 38 down),
    at the arm's speed; the HUD's own field of view is allowed for, so on the screen the barrel points at the target;
  - sends a round fired from the left hand where that barrel points - in turn (pistols, a rifle tapped: E27) the left
    hand's rounds, both at once (a rifle held) a second round from the magazine with each shot - through the weapon's
    own FireTrace (its spread, the camera's recoil, the flash at the turned gun by E27/E31's mirrored fire point).
My Mods switch "dual_aim": read from $app_data_root$\mod_manager.ltx when a level is first used, set by
level.dual_aim_switch(on); off, nothing turns and every round goes to the crosshair. Lua: level.dual_aim_set(id, point)
(point 0 chest, 1 head, 2 pelvis), dual_aim_clear(), dual_aim_target(), dual_aim_point(id, point), dual_aim_error()
(deg between the left barrel and its target, -1 none), dual_aim_switch(on), dual_aim_on(), dual_aim_tune(yaw_out,
yaw_in, up, down, deg_per_s, tau, pivot), dual_aim_info().
Files: xrGame/portal_mod_dualaim.{h,cpp} (new, from tools/engine_patches/e70/), player_hud.cpp (calc_dual_transform's
end), WeaponMagazined.cpp (state_Fire's FireTrace), level_script.cpp (the Lua functions), xrGame.vcxproj.
"""
import shutil
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
HERE = Path(__file__).resolve().parent
MARK = "portal-mod E70"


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


FIRE_OLD = """        if (m_iShotNum > m_iShootEffectorStart)
            FireTrace(p1, d);
        else
            FireTrace(m_vStartPos, m_vStartDir);
"""

FIRE_NEW = """        // portal-mod E70: dual wield split targeting - a round from the left hand goes to the left gun's own target (in turn:
        // this round; both at once: a second round from the magazine)
        {
            Fvector e70_p = m_iShotNum > m_iShootEffectorStart ? p1 : m_vStartPos, e70_d = m_iShotNum > m_iShootEffectorStart ? d : m_vStartDir;
            Fvector e70_p2, e70_d2;
            const int e70 = pm_dualaim::shot(this, e70_p, e70_d, e70_p2, e70_d2);
            FireTrace(e70_p, e70_d);
            if (e70 == 2 && !m_magazine.empty())
                FireTrace(e70_p2, e70_d2);
        }
"""


def main():
    for f in ("portal_mod_dualaim.h", "portal_mod_dualaim.cpp"):
        shutil.copyfile(HERE / "e70" / f, ENG / "xrGame" / f)
        print("copied", f)
    patch(r"xrGame\player_hud.cpp", [
        ('#include "weapon.h"\n', "after", '#include "portal_mod_dualaim.h" // portal-mod E70: dual wield split targeting\n'),
        ("    m_item_transform_dual._44_ = m_item_transform._44_;\n}\n", "replace",
         "    m_item_transform_dual._44_ = m_item_transform._44_;\n"
         "    pm_dualaim::turn_left(this); // portal-mod E70: the left gun turned at its own target\n}\n"),
    ])
    patch(r"xrGame\WeaponMagazined.cpp", [
        ('#include "portal_mod.h" // portal-mod E40\n', "after", '#include "portal_mod_dualaim.h" // portal-mod E70\n'),
        (FIRE_OLD, "replace", FIRE_NEW),
    ])
    patch(r"xrGame\level_script.cpp", [
        ('#include "portal_mod_destruct.h" // portal-mod E54\n', "after",
         '#include "portal_mod_dualaim.h" // portal-mod E70: dual wield split targeting\n'),
        ("void CLevel::script_register(lua_State* L)\n{\n", "after",
         "    pm_dualaim_script_register(L); // portal-mod E70: level.dual_aim_*\n"),
    ])
    patch(r"xrGame\xrGame.vcxproj", [
        ('    <ClCompile Include="portal_mod_replay.cpp" /><!-- portal-mod E53 -->\n', "after",
         '    <ClCompile Include="portal_mod_dualaim.cpp" /><!-- portal-mod E70 -->\n'),
    ])


if __name__ == "__main__":
    main()

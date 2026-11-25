"""portal-mod engine patch E49: the drone's FPV view without the game's own HUD (2026-11-24).

User, flying the acro drone (E48): «периодически, если ты крутишься, появляется прибор этот, детектор. И его можно
типа взять ... И прицел наш не пропадает. Там твой дроновский сделанный и стандартный юзеровский прицел, и они плохо
накладываются друг на друга». The main view is the drone's camera (E21's cine_cam), and the game's HUD still drew over
it: the crosshair with its distance, and - its ray from the camera hitting the drone's own collision box under the
nose, 0.5 m off - the pick-up prompt with the item's icon (the drone wears the simple detector's icon); and the
minimap, the health bars, the motion icon. level.hide_indicators() would hide all that but also every script window
(CUI::Render skips pUIGame->Render(), which draws them), so the drone's own display would go too.
Now:
  - level.drone_fpv_hud(on): while on, CUI::Render does not draw the main in-game window (minimap, health, icons, the
    pick-up prompt) and CHUDManager does not draw the HUD target (the crosshair, its distance, the target's name);
    script windows, news and the rest are drawn as before.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E49"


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
    ("""inline bool cine = false;
""", "after", """
// portal-mod E49: the drone flown by hand (level.drone_fpv_hud): the game's own HUD - the main in-game window (minimap,
// health, the pick-up prompt) and the crosshair with its target info - is not drawn; script windows still are
inline bool fpv_hud = false;
"""),
])

patch("xrGame/HUDManager.cpp", [
    ("""        if (psHUD_Flags.is(HUD_CROSSHAIR | HUD_CROSSHAIR_RT | HUD_CROSSHAIR_RT2))
            m_pHUDTarget->Render();
""", "replace", """        if (psHUD_Flags.is(HUD_CROSSHAIR | HUD_CROSSHAIR_RT | HUD_CROSSHAIR_RT2) && !portal_mod::fpv_hud) // portal-mod E49
            m_pHUDTarget->Render();
"""),
])

patch("xrGame/UI.cpp", [
    ("""#include "ui/UIPdaWnd.h"
""", "after", """#include "portal_mod.h" // portal-mod E49
"""),
    ("""        if (GameIndicatorsShown())
        {
            UIMainIngameWnd->Draw();
            m_pMessagesWnd->Draw();
        }
""", "replace", """        if (GameIndicatorsShown())
        {
            if (!portal_mod::fpv_hud) // portal-mod E49: the drone's FPV view: no minimap, health, pick-up prompt
                UIMainIngameWnd->Draw();
            m_pMessagesWnd->Draw();
        }
"""),
])

patch("xrGame/level_script.cpp", [
    ("""static void cine_cam_off() { portal_mod::cine = false; }
""", "before", """// portal-mod E49: the game's own HUD off over the drone's FPV view (its script windows stay)
static void drone_fpv_hud(bool on) { portal_mod::fpv_hud = on; }
"""),
    ("""            def("cine_cam_up", &cine_cam_up), // portal-mod E48
""", "after", """            def("drone_fpv_hud", &drone_fpv_hud), // portal-mod E49
"""),
])

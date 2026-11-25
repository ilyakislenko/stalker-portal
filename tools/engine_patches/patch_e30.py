"""portal-mod engine patch E30: dual wield in turn - the other hand's copy hides what the gun in hand hides (the T-800
video, 2026-11-16).

E27 gives the other hand its own copy of the HUD model (a second instance of the same visual) for guns fired in turn.
The weapon hides its HUD model's addon bones it does not carry (the scope, the silencer, the grenade launcher:
CWeapon::UpdateHUDAddonsVisibility -> attachable_hud_item::set_bone_visible on the live model only), and the copy kept
every bone shown: with two AK-74s tapped in turn (user: "tapping - in turn like the pistols, held down - both barrels
at once") the hand not firing held an AK with a huge PSO scope in front of the camera. Two pistols never showed it
(no addon bones). Now the copy takes the live model's bone visibility, bone by bone, every frame it is updated.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E30"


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


patch("xrGame/player_hud.cpp", [
    ("""        IKinematicsAnimated* ka = m_dual_model->dcast_PKinematicsAnimated();
        if (ka)
            ka->UpdateTracks();
""", "before",
     """        // portal-mod E30: the copy hides what the live model hides (the addon bones: scope, silencer, launcher)
        const u16 bc = m_model->LL_BoneCount();
        if (m_dual_model->LL_BoneCount() == bc)
        {
            for (u16 b = 0; b < bc; ++b)
            {
                const BOOL v = m_model->LL_GetBoneVisible(b);
                if (m_dual_model->LL_GetBoneVisible(b) != v)
                    m_dual_model->LL_SetBoneVisible(b, v, FALSE);
            }
        }
"""),
])

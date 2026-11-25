"""portal-mod engine patch E31: two rifles fired at once - the left hand's gun flashes too (the T-800 video, 2026-11-16).

E26 draws the gun in hand twice (as it is and mirrored) and both play every animation together - two rifles fired at
once. But the shot's effects come from the weapon's one fire point: the muzzle flash, the smoke and the shell came out
of the right hand's gun only. User, holding the trigger on two AK-74s: "visually one fires and the other does not".
Now, with dual on and not in turn (level.hud_dual(true), hud_dual_alt(false)) and the gun on the HUD, every shot also
plays the flame (auto-removed, it does not follow the muzzle - a flash is a few frames), the smoke and the shell at the
mirrored gun's points: attachable_hud_item::dual_mirror_firedeps() = setup_firedeps() through the mirror transform.
Needs E26 + E27.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E31"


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


patch("xrGame/player_hud.h", [
    ("""    void setup_firedeps(firedeps& fd);
""", "after",
     """    // portal-mod E31: the fire deps of the mirrored gun (dual wield, both at once: the left hand's flash, smoke, shell)
    bool m_e31_mirror{};
    void dual_mirror_firedeps(firedeps& fd);
"""),
])

patch("xrGame/player_hud.cpp", [
    ("""    const Fmatrix& m_item_transform = dual_swapped() ? m_item_transform_dual : this->m_item_transform; // portal-mod E27
""", "replace",
     """    const Fmatrix& m_item_transform = (dual_swapped() || m_e31_mirror) ? m_item_transform_dual : this->m_item_transform; // portal-mod E27, E31
"""),
    ("""player_hud_motion* attachable_hud_item::find_motion(const shared_str& name)
""", "before",
     """// portal-mod E31: setup_firedeps() through the mirror transform
void attachable_hud_item::dual_mirror_firedeps(firedeps& fd)
{
    m_e31_mirror = true;
    setup_firedeps(fd);
    m_e31_mirror = false;
}

"""),
])

patch("xrGame/WeaponMagazined.cpp", [
    ("""#include "WeaponBinocularsVision.h"
""", "after",
     """#include "player_hud.h" // portal-mod E31
"""),
    ("""    //дым из ствола
    StartSmokeParticles(get_LastFP(), vel);

    update_visual_bullet_textures();
}
""", "replace",
     """    //дым из ствола
    StartSmokeParticles(get_LastFP(), vel);

    // portal-mod E31: two rifles at once (dual wield, not in turn) - the left hand's gun flashes, smokes, drops a shell
    {
        extern bool g_hud_dual, g_hud_dual_alt;
        attachable_hud_item* hi = (g_hud_dual && !g_hud_dual_alt && ParentIsActor() && IsHudModeNow()) ? HudItemData() : nullptr;
        if (hi)
        {
            firedeps fd2;
            hi->dual_mirror_firedeps(fd2);
            const BOOL hud = IsHudModeNow() && m_bParticlesHudMode;
            if (ShouldPlayFlameParticles() && m_sFlameParticlesCurrent.size())
            {
                CParticlesObject* p = CParticlesObject::Create(*m_sFlameParticlesCurrent, TRUE);
                Fmatrix m = fd2.m_FireParticlesXForm;
                m.c.set(fd2.vLastFP);
                p->UpdateParent(m, vel);
                p->Play(hud);
            }
            if (m_sSmokeParticlesCurrent.size())
            {
                CParticlesObject* p = CParticlesObject::Create(*m_sSmokeParticlesCurrent, TRUE);
                Fmatrix m = fd2.m_FireParticlesXForm;
                m.c.set(fd2.vLastFP);
                p->UpdateParent(m, vel);
                p->Play(hud);
            }
            if (m_sShellParticles.size())
            {
                CParticlesObject* p = CParticlesObject::Create(*m_sShellParticles, TRUE);
                Fmatrix m = get_ParticlesXFORM();
                m.c.set(fd2.vLastSP);
                p->UpdateParent(m, vel);
                p->Play(hud);
            }
        }
    }

    update_visual_bullet_textures();
}
"""),
])

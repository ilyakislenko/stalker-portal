"""portal-mod engine patch E40: from a scene's camera the shot leaves the gun's muzzle, not the robot's head (the T-800
video, 2026-11-23).

User (the Mi-24 nose gun take): "the fire starts somewhere in your head instead of at the end of the barrel". With
level.cine_cam on, the actor is still in first-person mode: the weapon's fire deps (flash, smoke, shell, light) came
from the HUD model's fire point (by the eyes, the HUD not drawn - E21), and E28 sends the bullet - its tracer - from the
actor's eyes. Now, while portal_mod::cine:
  - CWeapon::IsHudModeNow() is false: the particles play in the world, not in the HUD pass;
  - UpdateFireDependencies_internal and ForceUpdateFireParticles take the third-person branch: the world model's
    fire_point / shell_point in the hands (the weapon section's own fire_point, world-model space);
  - CActor::g_fireParams (E28's branch): a gun's bullet starts at that muzzle and flies to the point the eyes look at
    (the first thing on the eye line from 1.5 m out - past the gun in the hands - 300 m at most), so the hit lands where
    the scene aims and the tracer starts at the barrel;
  - the two-gun pose (E31 / E36): E31's mirrored flash was the HUD's (by the head too); the left gun now flashes,
    smokes and drops its shell at its own world muzzle. E36/E39's matrix of the second gun moved into
    CWeapon::TpDualLeftXform(), shared by the render and the flash.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E40"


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


patch("xrGame/Weapon.h", [
    ("""    virtual bool IsHudModeNow();
""", "after", """
public:
    bool TpDualLeftXform(Fmatrix& m2); // portal-mod E40: the second gun of the third-person two-gun pose (E36/E39)

protected:
"""),
])

E36_OLD = """    // portal-mod E36: the second gun of the two-gun pose - the same world model again in the left hand (the right
    // gun's matrix moved by right hand -> left hand; the dsgraph copies the matrix, so a local one will do)
    if (auto pA = smart_cast<CActor*>(H_Parent()); pA && pA->m_tp_dual && Visual() && !IsHidden() &&
        !(root && root->renderable_HUD() && GetHUDmode()) && pA->m_tp_dual_hand[0] != BI_NONE && pA->m_tp_dual_hand[1] != BI_NONE)
    {
        if (IKinematics* K = smart_cast<IKinematics*>(pA->Visual()))
        {
            // portal-mod E39: the right gun's mirror image across the chest's middle plane (axes reflected, the gun's own
            // x flipped back to a proper turn), off the left hand as the right gun is off the right hand, reflected
            Fmatrix inv, gm;
            inv.invert(pA->XFORM());
            gm.mul_43(inv, XFORM());
            const Fmatrix& HR = K->LL_GetTransform(pA->m_tp_dual_hand[0]);
            const Fmatrix& HL = K->LL_GetTransform(pA->m_tp_dual_hand[1]);
            Fvector n;
            n.set(1.f, 0.f, 0.f);
            if (pA->m_tp_chest != BI_NONE)
                K->LL_GetTransform(pA->m_tp_chest).transform_dir(n, pA->m_tp_chest_lat);
            n.normalize_safe();
            auto refl = [&n](const Fvector& v) { return Fvector().set(v).mad(n, -2.f * n.dotproduct(v)); };
            Fvector i2 = refl(gm.i), j2 = refl(gm.j), k2 = refl(gm.k), c2;
            i2.invert();
            c2.add(HL.c, refl(Fvector().sub(gm.c, HR.c)));
            Fmatrix m2m, m2;
            m2m.set(i2, j2, k2, c2);
            m2.mul_43(pA->XFORM(), m2m);
            // portal-mod E37: the render graph takes a visual once a pass - the second copy let in (E26b's flag)
            extern bool g_r_dsgraph_dup_ok;
            g_r_dsgraph_dup_ok = true;
            ::Render->add_Visual(context_id, root, Visual(), m2);
            g_r_dsgraph_dup_ok = false;
        }
    }
}
"""

E36_NEW = """    // portal-mod E36: the second gun of the two-gun pose - the same world model again in the left hand (the dsgraph
    // copies the matrix, so a local one will do; portal-mod E40: the matrix from TpDualLeftXform)
    Fmatrix m2;
    if (!(root && root->renderable_HUD() && GetHUDmode()) && TpDualLeftXform(m2))
    {
        // portal-mod E37: the render graph takes a visual once a pass - the second copy let in (E26b's flag)
        extern bool g_r_dsgraph_dup_ok;
        g_r_dsgraph_dup_ok = true;
        ::Render->add_Visual(context_id, root, Visual(), m2);
        g_r_dsgraph_dup_ok = false;
    }
}

// portal-mod E40 (E36/E39's matrix, moved out of renderable_Render): the second gun of the third-person two-gun pose
bool CWeapon::TpDualLeftXform(Fmatrix& m2)
{
    auto pA = smart_cast<CActor*>(H_Parent());
    if (!pA || !pA->m_tp_dual || !Visual() || IsHidden() || pA->m_tp_dual_hand[0] == BI_NONE || pA->m_tp_dual_hand[1] == BI_NONE)
        return false;
    IKinematics* K = smart_cast<IKinematics*>(pA->Visual());
    if (!K)
        return false;
    // portal-mod E39: the right gun's mirror image across the chest's middle plane (axes reflected, the gun's own
    // x flipped back to a proper turn), off the left hand as the right gun is off the right hand, reflected
    Fmatrix inv, gm;
    inv.invert(pA->XFORM());
    gm.mul_43(inv, XFORM());
    const Fmatrix& HR = K->LL_GetTransform(pA->m_tp_dual_hand[0]);
    const Fmatrix& HL = K->LL_GetTransform(pA->m_tp_dual_hand[1]);
    Fvector n;
    n.set(1.f, 0.f, 0.f);
    if (pA->m_tp_chest != BI_NONE)
        K->LL_GetTransform(pA->m_tp_chest).transform_dir(n, pA->m_tp_chest_lat);
    n.normalize_safe();
    auto refl = [&n](const Fvector& v) { return Fvector().set(v).mad(n, -2.f * n.dotproduct(v)); };
    Fvector i2 = refl(gm.i), j2 = refl(gm.j), k2 = refl(gm.k), c2;
    i2.invert();
    c2.add(HL.c, refl(Fvector().sub(gm.c, HR.c)));
    Fmatrix m2m;
    m2m.set(i2, j2, k2, c2);
    m2.mul_43(pA->XFORM(), m2m);
    return true;
}
"""

patch("xrGame/Weapon.cpp", [
    ("""#include "actor.h"
""", "after", """#include "portal_mod.h" // portal-mod E40
"""),
    ("""        UpdateXForm();

        if (GetHUDmode())
        {
            HudItemData()->setup_firedeps(m_current_firedeps);""", "replace", """        UpdateXForm();

        if (GetHUDmode() && !portal_mod::cine) // portal-mod E40: from a scene's camera - the world model's muzzle
        {
            HudItemData()->setup_firedeps(m_current_firedeps);"""),
    ("""    if (!GetHUDmode())
    { // update particlesXFORM real bullet direction""", "replace", """    if (!GetHUDmode() || portal_mod::cine) // portal-mod E40
    { // update particlesXFORM real bullet direction"""),
    ("""bool CWeapon::IsHudModeNow() { return (HudItemData() != nullptr); }""", "replace",
     """bool CWeapon::IsHudModeNow() { return (HudItemData() != nullptr) && !portal_mod::cine; } // portal-mod E40: world particles from a scene's camera"""),
    (E36_OLD, "replace", E36_NEW),
])

patch("xrGame/WeaponMagazined.cpp", [
    ("""#include "player_hud.h" // portal-mod E31
""", "after", """#include "portal_mod.h" // portal-mod E40
"""),
    ("""    update_visual_bullet_textures();""", "before", """    // portal-mod E40: from a scene's camera E31's mirror (the HUD's, by the head) is off; the left gun of the
    // third-person pose flashes, smokes and drops its shell at its own world muzzle
    if (portal_mod::cine)
    {
        extern bool g_hud_dual, g_hud_dual_alt;
        Fmatrix m2;
        if (g_hud_dual && !g_hud_dual_alt && ParentIsActor() && TpDualLeftXform(m2))
        {
            Fvector fp2, sp2;
            m2.transform_tiny(fp2, vLoadedFirePoint);
            m2.transform_tiny(sp2, vLoadedShellPoint);
            Fmatrix m = m2;
            m.c.set(fp2);
            if (ShouldPlayFlameParticles() && m_sFlameParticlesCurrent.size())
            {
                CParticlesObject* p = CParticlesObject::Create(*m_sFlameParticlesCurrent, TRUE);
                p->UpdateParent(m, vel);
                p->Play(FALSE);
            }
            if (m_sSmokeParticlesCurrent.size())
            {
                CParticlesObject* p = CParticlesObject::Create(*m_sSmokeParticlesCurrent, TRUE);
                p->UpdateParent(m, vel);
                p->Play(FALSE);
            }
            if (m_sShellParticles.size())
            {
                CParticlesObject* p = CParticlesObject::Create(*m_sShellParticles, TRUE);
                Fmatrix ms = m2;
                ms.c.set(sp2);
                p->UpdateParent(ms, vel);
                p->Play(FALSE);
            }
        }
    }

"""),
])

patch("xrGame/Actor_Weapon.cpp", [
    ("""        fire_dir = cam_Active()->Direction();
        fire_pos = cam_Active()->Position();
    }
""", "replace", """        fire_dir = cam_Active()->Direction();
        fire_pos = cam_Active()->Position();
        // portal-mod E40: a gun's bullet leaves its world model's muzzle, toward the point the eyes look at (the first
        // thing on the eye line from 1.5 m out - past the gun in the hands - 300 m at most): the tracer starts at the
        // barrel, the hit lands where the scene aims
        if (auto w = smart_cast<CWeapon*>(pHudItem); w && !for_cursor && !smart_cast<CWeaponKnife*>(pHudItem) &&
            !smart_cast<CMissile*>(pHudItem) && !smart_cast<CWeaponBinoculars*>(pHudItem))
        {
            float range = 300.f;
            Fvector from;
            from.mad(fire_pos, fire_dir, 1.5f);
            collide::rq_result RQ;
            if (Level().ObjectSpace.RayPick(from, fire_dir, range, collide::rqtBoth, RQ, this))
                range = RQ.range;
            Fvector aim, d2;
            aim.mad(from, fire_dir, range);
            const Fvector mz = w->get_LastFP();
            d2.sub(aim, mz);
            if (d2.magnitude() > 0.3f)
            {
                d2.normalize();
                fire_pos = mz;
                fire_dir = d2;
            }
        }
    }
"""),
])

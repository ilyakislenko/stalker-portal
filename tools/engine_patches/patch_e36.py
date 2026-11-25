"""portal-mod engine patch E36: two guns in the third person (the T-800 video, 2026-11-18).

User: "with two rifles or pistols it all looks right in first person, a gun in each hand, but in third person it walks
with one - design a proper walk holding the pistols or rifles out at arm's length". The first-person pair is E26/E27
(player_hud's m_dual_model); the body seen from outside kept the stock one-gun pose. Now, while the script keeps it on
(level.actor_tp_dual(true, point) each frame; off with false):
  - both arms are held out at the point (E34's right-arm aim, the same for the left arm: upper arm, then forearm turned
    about their joints so the arm points at it);
  - the gun in the right hand points from the hand at the point (stock: from the right hand to the left, which no longer
    holds the fore-end), its roll from the hand as before;
  - a second copy of the same world model is drawn in the left hand: the right gun's matrix moved by right hand -> left
    hand (the dsgraph copies each item's matrix, so one visual goes in twice).
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E36"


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


patch("xrGame/Actor.h", [
    ("""    Fvector m_arm_axis[2]{}; // upper arm -> elbow, forearm -> wrist, each in the bone's own frame
""", "after", """    // portal-mod E36: two guns in the third person - both arms held out at a point, a second copy of the weapon in the
    // left hand (the script keeps it on each frame: level.actor_tp_dual(true, point))
    void portal_mod_tp_dual(bool on, const Fvector& target);
    static void LArmAimUpperCallback(CBoneInstance*);
    static void LArmAimForeCallback(CBoneInstance*);
    bool m_tp_dual{};
    Fvector m_tp_dual_target{};
    Fvector m_larm_axis[2]{};
    u16 m_tp_dual_hand[2]{BI_NONE, BI_NONE}; // the right hand, the left hand
"""),
])

patch("xrGame/ActorAnimation.cpp", [
    ("""void CActor::ArmAimUpperCallback(CBoneInstance* B)
{
    CActor* A = static_cast<CActor*>(B->callback_param());
    portal_aim_bone(B, A->m_arm_axis[0], A->m_arm_aim_target, A->XFORM(), A->m_arm_aim_k);
}

void CActor::ArmAimForeCallback(CBoneInstance* B)
{
    CActor* A = static_cast<CActor*>(B->callback_param());
    portal_aim_bone(B, A->m_arm_axis[1], A->m_arm_aim_target, A->XFORM(), A->m_arm_aim_k);
}
""", "replace", """void CActor::ArmAimUpperCallback(CBoneInstance* B)
{
    CActor* A = static_cast<CActor*>(B->callback_param());
    if (A->m_arm_aim_k <= 0.f && A->m_tp_dual) // portal-mod E36: the two-gun pose when no E34 aim is on
        portal_aim_bone(B, A->m_arm_axis[0], A->m_tp_dual_target, A->XFORM(), 1.f);
    else
        portal_aim_bone(B, A->m_arm_axis[0], A->m_arm_aim_target, A->XFORM(), A->m_arm_aim_k);
}

void CActor::ArmAimForeCallback(CBoneInstance* B)
{
    CActor* A = static_cast<CActor*>(B->callback_param());
    if (A->m_arm_aim_k <= 0.f && A->m_tp_dual) // portal-mod E36
        portal_aim_bone(B, A->m_arm_axis[1], A->m_tp_dual_target, A->XFORM(), 1.f);
    else
        portal_aim_bone(B, A->m_arm_axis[1], A->m_arm_aim_target, A->XFORM(), A->m_arm_aim_k);
}

// portal-mod E36: the left arm, held out at the same point while the two-gun pose is on
void CActor::LArmAimUpperCallback(CBoneInstance* B)
{
    CActor* A = static_cast<CActor*>(B->callback_param());
    if (A->m_tp_dual)
        portal_aim_bone(B, A->m_larm_axis[0], A->m_tp_dual_target, A->XFORM(), 1.f);
}

void CActor::LArmAimForeCallback(CBoneInstance* B)
{
    CActor* A = static_cast<CActor*>(B->callback_param());
    if (A->m_tp_dual)
        portal_aim_bone(B, A->m_larm_axis[1], A->m_tp_dual_target, A->XFORM(), 1.f);
}

void CActor::portal_mod_tp_dual(bool on, const Fvector& target)
{
    m_tp_dual = on;
    m_tp_dual_target = target;
}
"""),
])

patch("xrGame/Actor_Network.cpp", [
    ("""        V->LL_GetBoneInstance(ua).set_callback(bctCustom, ArmAimUpperCallback, this);
        V->LL_GetBoneInstance(fa).set_callback(bctCustom, ArmAimForeCallback, this);
    }
""", "after", """    // portal-mod E36: the left arm for the two-gun pose; both hands for the second gun's place
    const u16 lua = V->LL_BoneID("bip01_l_upperarm"), lfa = V->LL_BoneID("bip01_l_forearm"), lhb = V->LL_BoneID("bip01_l_hand");
    m_tp_dual_hand[0] = hb;
    m_tp_dual_hand[1] = lhb;
    if (lua != BI_NONE && lfa != BI_NONE && lhb != BI_NONE)
    {
        m_larm_axis[0].set(V->LL_GetData(lfa).bind_transform.c);
        m_larm_axis[1].set(V->LL_GetData(lhb).bind_transform.c);
        m_larm_axis[0].normalize_safe();
        m_larm_axis[1].normalize_safe();
        V->LL_GetBoneInstance(lua).set_callback(bctCustom, LArmAimUpperCallback, this);
        V->LL_GetBoneInstance(lfa).set_callback(bctCustom, LArmAimForeCallback, this);
    }
"""),
    ("""    for (const char* b : {"bip01_r_upperarm", "bip01_r_forearm"}) // portal-mod E34
""", "replace", """    for (const char* b : {"bip01_r_upperarm", "bip01_r_forearm", "bip01_l_upperarm", "bip01_l_forearm"}) // portal-mod E34, E36
"""),
])

patch("xrGame/Weapon.cpp", [
    ("""        const Fmatrix& mL = V->LL_GetTransform(u16(boneL));
        const Fmatrix& mR = V->LL_GetTransform(u16(boneR));
        // Calculate
        Fmatrix mRes;
        Fvector R, D, N;
        D.sub(mL.c, mR.c);
""", "replace", """        const Fmatrix& mL = V->LL_GetTransform(u16(boneL));
        const Fmatrix& mR = V->LL_GetTransform(u16(boneR));
        // Calculate
        Fmatrix mRes;
        Fvector R, D, N;
        D.sub(mL.c, mR.c);
        // portal-mod E36: the two-gun pose - the left hand is off the fore-end: the gun from the right hand at the point
        if (auto pA = smart_cast<CActor*>(E); pA && pA->m_tp_dual)
        {
            Fmatrix inv;
            inv.invert(E->XFORM());
            Fvector tgt;
            inv.transform_tiny(tgt, pA->m_tp_dual_target);
            D.sub(tgt, mR.c);
        }
"""),
    ("""void CWeapon::renderable_Render(u32 context_id, IRenderable* root)
{
    UpdateXForm();

    //нарисовать подсветку
    RenderLight();

    inherited::renderable_Render(context_id, root);
}
""", "replace", """void CWeapon::renderable_Render(u32 context_id, IRenderable* root)
{
    UpdateXForm();

    //нарисовать подсветку
    RenderLight();

    inherited::renderable_Render(context_id, root);

    // portal-mod E36: the second gun of the two-gun pose - the same world model again in the left hand (the right
    // gun's matrix moved by right hand -> left hand; the dsgraph copies the matrix, so a local one will do)
    if (auto pA = smart_cast<CActor*>(H_Parent()); pA && pA->m_tp_dual && Visual() && !IsHidden() &&
        !(root && root->renderable_HUD() && GetHUDmode()) && pA->m_tp_dual_hand[0] != BI_NONE && pA->m_tp_dual_hand[1] != BI_NONE)
    {
        if (IKinematics* K = smart_cast<IKinematics*>(pA->Visual()))
        {
            Fvector r, l;
            pA->XFORM().transform_tiny(r, K->LL_GetTransform(pA->m_tp_dual_hand[0]).c);
            pA->XFORM().transform_tiny(l, K->LL_GetTransform(pA->m_tp_dual_hand[1]).c);
            Fmatrix m2 = XFORM();
            m2.c.add(Fvector().sub(l, r));
            ::Render->add_Visual(context_id, root, Visual(), m2);
        }
    }
}
"""),
])

patch("xrGame/level_script.cpp", [
    ("""static void portal_fly_actor(Fvector v) // portal-mod E17""", "before",
     """static void actor_tp_dual(bool on, Fvector p) // portal-mod E36: two guns in the third person, both arms out at p
{
    if (CActor* a = Actor())
        a->portal_mod_tp_dual(on, p);
}

"""),
    ("""            def("actor_arm_aim", &actor_arm_aim), // portal-mod E34
""", "after", """            def("actor_tp_dual", &actor_tp_dual), // portal-mod E36
"""),
])

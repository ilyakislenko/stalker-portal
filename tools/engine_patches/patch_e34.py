"""portal-mod engine patch E34: the actor's right arm held out at a point by the script (the T-800 video, 2026-11-17).

The Agroprom underground's bloodsucker scene: the robot catches the bloodsucker (E33's puppet) by the throat and holds
it up. In third person the actor's body went on playing its idle - it stood with its arms down while the creature
hung in the air in front of it (user: "from the side he just stands there and the bloodsucker hangs in the air!").
  level.actor_arm_aim(pos, k) - bone callbacks (bctCustom, after the animation's matrix, before the children) turn
      bip01_r_upperarm, then bip01_r_forearm about their own origins so each one's axis to the next joint points at
      pos (world), blended from the animation's arm by k (0..1); k = 0 is off. The script ramps k up on the lunge,
      keeps pos on the bloodsucker's neck and ramps it down after the drop.
And a puppet's corpse does not collide with characters (CCharacterPhysicsSupport::DoCharacterShellCollide): the
bloodsucker killed in the robot's hand made its ragdoll inside the actor's capsule and was thrown 0.4 m off the hand.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E34"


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
    ("""    void portal_mod_place(const Fvector& p); // portal-mod E12: teleport with no collision correction
""", "after", """    // portal-mod E34: the right arm held out at a point in the world (the T-800 video: the bloodsucker held by the
    // throat - the third-person body raises its arm to it); k 0..1 blends from the animation's arm, 0 = off
    void portal_mod_arm_aim(const Fvector& target, float k);
    static void ArmAimUpperCallback(CBoneInstance*);
    static void ArmAimForeCallback(CBoneInstance*);
    Fvector m_arm_aim_target{};
    float m_arm_aim_k{};
    Fvector m_arm_axis[2]{}; // upper arm -> elbow, forearm -> wrist, each in the bone's own frame
"""),
])

patch("xrGame/Actor_Network.cpp", [
    ("""    V->LL_GetBoneInstance(u16(head_bone)).set_callback(bctCustom, HeadCallback, this);
""", "after", """    // portal-mod E34: the right arm, aimed by the script (off while m_arm_aim_k is 0)
    const u16 ua = V->LL_BoneID("bip01_r_upperarm"), fa = V->LL_BoneID("bip01_r_forearm"), hb = V->LL_BoneID("bip01_r_hand");
    if (ua != BI_NONE && fa != BI_NONE && hb != BI_NONE)
    {
        m_arm_axis[0].set(V->LL_GetData(fa).bind_transform.c);
        m_arm_axis[1].set(V->LL_GetData(hb).bind_transform.c);
        m_arm_axis[0].normalize_safe();
        m_arm_axis[1].normalize_safe();
        V->LL_GetBoneInstance(ua).set_callback(bctCustom, ArmAimUpperCallback, this);
        V->LL_GetBoneInstance(fa).set_callback(bctCustom, ArmAimForeCallback, this);
    }
"""),
    ("""    V->LL_GetBoneInstance(u16(head_bone)).reset_callback();
""", "after", """    for (const char* b : {"bip01_r_upperarm", "bip01_r_forearm"}) // portal-mod E34
        if (const u16 id = V->LL_BoneID(b); id != BI_NONE)
            V->LL_GetBoneInstance(id).reset_callback();
"""),
])

patch("xrGame/ActorAnimation.cpp", [
    ("""void STorsoWpn::Create(IKinematicsAnimated* K, LPCSTR base0, LPCSTR base1)""", "before", """// portal-mod E34: a bone of the right arm turned about its own origin so its axis (to the next joint) points at the
// script's target, by k (the children follow: the upper arm, then the forearm, leave the arm straight at the point)
static void portal_aim_bone(CBoneInstance* B, const Fvector& axis, const Fvector& target_world, const Fmatrix& xform, float k)
{
    if (k <= 0.f || axis.square_magnitude() < EPS)
        return;
    Fmatrix inv;
    inv.invert(xform);
    Fvector tgt;
    inv.transform_tiny(tgt, target_world);
    Fmatrix& M = B->mTransform;
    Fvector cur;
    M.transform_dir(cur, axis);
    if (cur.square_magnitude() < EPS)
        return;
    cur.normalize();
    Fvector want;
    want.sub(tgt, M.c);
    if (want.magnitude() < 0.05f)
        return;
    want.normalize();
    Fvector ax;
    ax.crossproduct(cur, want);
    const float s = ax.magnitude(), c = cur.dotproduct(want);
    if (s < 1e-6f)
        return;
    ax.div(s);
    const float ang = atan2f(s, c) * _min(k, 1.f), ca = _cos(ang), sa = _sin(ang);
    auto rod = [&](Fvector& v) { // Rodrigues: v about ax by ang
        Fvector kxv;
        kxv.crossproduct(ax, v);
        const float kd = ax.dotproduct(v);
        Fvector r;
        r.set(v).mul(ca).mad(kxv, sa).mad(ax, kd * (1.f - ca));
        v.set(r);
    };
    rod(M.i);
    rod(M.j);
    rod(M.k);
}

void CActor::ArmAimUpperCallback(CBoneInstance* B)
{
    CActor* A = static_cast<CActor*>(B->callback_param());
    portal_aim_bone(B, A->m_arm_axis[0], A->m_arm_aim_target, A->XFORM(), A->m_arm_aim_k);
}

void CActor::ArmAimForeCallback(CBoneInstance* B)
{
    CActor* A = static_cast<CActor*>(B->callback_param());
    portal_aim_bone(B, A->m_arm_axis[1], A->m_arm_aim_target, A->XFORM(), A->m_arm_aim_k);
}

void CActor::portal_mod_arm_aim(const Fvector& target, float k)
{
    m_arm_aim_target = target;
    m_arm_aim_k = k;
}

"""),
])

patch("xrGame/level_script.cpp", [
    ("""static void portal_fly_actor(Fvector v) // portal-mod E17""", "before", """static void actor_arm_aim(Fvector p, float k) // portal-mod E34: the third-person body's right arm held out at p
{
    if (CActor* a = Actor())
        a->portal_mod_arm_aim(p, k);
}

"""),
    ("""def("cine_cam_on", &cine_cam_on), // portal-mod E21
""", "after", """            def("actor_arm_aim", &actor_arm_aim), // portal-mod E34
"""),
])

patch("xrGame/CharacterPhysicsSupport.cpp", [
    ("""bool CCharacterPhysicsSupport::DoCharacterShellCollide()
{
""", "after", """    // portal-mod E34: a puppet's corpse (E33: the bloodsucker killed in the robot's hand) does not collide with
    // characters - its ragdoll was thrown 0.4 m off the hand out of the actor's capsule the moment it was made
    if (CCustomMonster* cm = smart_cast<CCustomMonster*>(&m_EntityAlife); cm && cm->m_puppet)
        return false;
"""),
])

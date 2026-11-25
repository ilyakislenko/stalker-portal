"""portal-mod engine patch E38: the two-gun pose's torso squared to its point (the T-800 video, 2026-11-18).

User (after the NII show take 21): "holding two rifles in the third person it walks sideways, and one arm ends up coming
straight out of its chest - it goes through the textures; either turn the arm out or turn the body straight". The stock
rifle stance twists the chest about half a turn to the right (the left shoulder forward, for the fore-end); E36 only
turns the arms at the point, so the right arm crossed the chest from the far shoulder. Now, while the two-gun pose is on
(m_tp_dual), the spine's three bones are each yawed about the model's up after their stock spin, so the chest's forward
(the bind pose's, square to the shoulders) turns to the point: bip01_spine a third of the way, bip01_spine1 half of what
is left, bip01_spine2 the rest (at most 70 degrees a bone) - the arms then go out from their own shoulders; the head
squared to the point too (its stock spin would turn it on past the chest).
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E38"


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
    ("""    u16 m_tp_dual_hand[2]{BI_NONE, BI_NONE}; // the right hand, the left hand
""", "after", """    Fvector m_spine_fwd[4]{}; // portal-mod E38: the chest's forward in bip01_spine/spine1/spine2/head's own frames
"""),
])

SPIN = """    Fvector c = B->mTransform.c;
    spin.setXYZ(-bone_pitch, bone_yaw, bone_roll);
    B->mTransform.mulA_43(spin);
    B->mTransform.c = c;
}"""

patch("xrGame/ActorAnimation.cpp", [
    ("""void CActor::Spin0Callback(CBoneInstance* B)
{""", "before", """// portal-mod E38: a spine bone yawed about the model's up (about its own origin) so the chest's forward - fwd_local in
// the bone's frame - turns k of the way to the point (seen from above); the bones after it follow
static void portal_face_bone(CBoneInstance* B, const Fvector& fwd_local, const Fvector& target_world, const Fmatrix& xform, float k)
{
    if (fwd_local.square_magnitude() < EPS)
        return;
    Fmatrix inv;
    inv.invert(xform);
    Fvector tgt;
    inv.transform_tiny(tgt, target_world);
    Fmatrix& M = B->mTransform;
    Fvector cur, want;
    M.transform_dir(cur, fwd_local);
    want.sub(tgt, M.c);
    cur.y = 0.f;
    want.y = 0.f;
    if (cur.square_magnitude() < EPS || want.square_magnitude() < 0.01f)
        return;
    cur.normalize();
    want.normalize();
    const float s = cur.z * want.x - cur.x * want.z; // (cur x want).y
    float ang = atan2f(s, cur.dotproduct(want)) * k;
    clamp(ang, -1.22f, 1.22f);
    const float ca = _cos(ang), sa = _sin(ang);
    auto rot = [&](Fvector& v) { // about (0, 1, 0) by ang (Rodrigues)
        const float x = v.x, z = v.z;
        v.x = x * ca + z * sa;
        v.z = z * ca - x * sa;
    };
    rot(M.i);
    rot(M.j);
    rot(M.k);
}

"""),
    ("""    float bone_yaw = angle_normalize_signed(A->r_torso.yaw - A->r_model_yaw - A->r_model_yaw_delta) * y_spin0_factor;
    float bone_pitch = angle_normalize_signed(A->r_torso.pitch) * p_spin0_factor;
    float bone_roll = angle_normalize_signed(A->r_torso.roll) * r_spin0_factor;
""" + SPIN, "replace", """    float bone_yaw = angle_normalize_signed(A->r_torso.yaw - A->r_model_yaw - A->r_model_yaw_delta) * y_spin0_factor;
    float bone_pitch = angle_normalize_signed(A->r_torso.pitch) * p_spin0_factor;
    float bone_roll = angle_normalize_signed(A->r_torso.roll) * r_spin0_factor;
    Fvector c = B->mTransform.c;
    spin.setXYZ(-bone_pitch, bone_yaw, bone_roll);
    B->mTransform.mulA_43(spin);
    B->mTransform.c = c;
    if (A->m_tp_dual) // portal-mod E38
        portal_face_bone(B, A->m_spine_fwd[0], A->m_tp_dual_target, A->XFORM(), 0.34f);
}"""),
    ("""    float bone_yaw = angle_normalize_signed(A->r_torso.yaw - A->r_model_yaw - A->r_model_yaw_delta) * y_spin1_factor;
    float bone_pitch = angle_normalize_signed(A->r_torso.pitch) * p_spin1_factor;
    float bone_roll = angle_normalize_signed(A->r_torso.roll) * r_spin1_factor;
""" + SPIN, "replace", """    float bone_yaw = angle_normalize_signed(A->r_torso.yaw - A->r_model_yaw - A->r_model_yaw_delta) * y_spin1_factor;
    float bone_pitch = angle_normalize_signed(A->r_torso.pitch) * p_spin1_factor;
    float bone_roll = angle_normalize_signed(A->r_torso.roll) * r_spin1_factor;
    Fvector c = B->mTransform.c;
    spin.setXYZ(-bone_pitch, bone_yaw, bone_roll);
    B->mTransform.mulA_43(spin);
    B->mTransform.c = c;
    if (A->m_tp_dual) // portal-mod E38
        portal_face_bone(B, A->m_spine_fwd[1], A->m_tp_dual_target, A->XFORM(), 0.5f);
}"""),
    ("""    float bone_yaw = angle_normalize_signed(A->r_torso.yaw - A->r_model_yaw - A->r_model_yaw_delta) * y_shoulder_factor;
    float bone_pitch = angle_normalize_signed(A->r_torso.pitch) * p_shoulder_factor;
    float bone_roll = angle_normalize_signed(A->r_torso.roll) * r_shoulder_factor;
""" + SPIN, "replace", """    float bone_yaw = angle_normalize_signed(A->r_torso.yaw - A->r_model_yaw - A->r_model_yaw_delta) * y_shoulder_factor;
    float bone_pitch = angle_normalize_signed(A->r_torso.pitch) * p_shoulder_factor;
    float bone_roll = angle_normalize_signed(A->r_torso.roll) * r_shoulder_factor;
    Fvector c = B->mTransform.c;
    spin.setXYZ(-bone_pitch, bone_yaw, bone_roll);
    B->mTransform.mulA_43(spin);
    B->mTransform.c = c;
    if (A->m_tp_dual) // portal-mod E38
        portal_face_bone(B, A->m_spine_fwd[2], A->m_tp_dual_target, A->XFORM(), 1.f);
}"""),
    ("""    float bone_yaw = angle_normalize_signed(A->r_torso.yaw - A->r_model_yaw - A->r_model_yaw_delta) * y_head_factor;
    float bone_pitch = angle_normalize_signed(A->r_torso.pitch) * p_head_factor;
    float bone_roll = angle_normalize_signed(A->r_torso.roll) * r_head_factor;
""" + SPIN, "replace", """    float bone_yaw = angle_normalize_signed(A->r_torso.yaw - A->r_model_yaw - A->r_model_yaw_delta) * y_head_factor;
    float bone_pitch = angle_normalize_signed(A->r_torso.pitch) * p_head_factor;
    float bone_roll = angle_normalize_signed(A->r_torso.roll) * r_head_factor;
    Fvector c = B->mTransform.c;
    spin.setXYZ(-bone_pitch, bone_yaw, bone_roll);
    B->mTransform.mulA_43(spin);
    B->mTransform.c = c;
    if (A->m_tp_dual) // portal-mod E38
        portal_face_bone(B, A->m_spine_fwd[3], A->m_tp_dual_target, A->XFORM(), 1.f);
}"""),
])

patch("xrGame/Actor_Network.cpp", [
    ("""    // portal-mod E36: the left arm for the two-gun pose; both hands for the second gun's place
""", "before", """    // portal-mod E38: the chest's forward in each spine bone's own frame - the bind pose's, square to the shoulders
    // (right upper arm - left upper arm, crossed with up), turned into the bone's frame by its model-to-bone matrix
    {
        const u16 lu = V->LL_BoneID("bip01_l_upperarm"), ru = V->LL_BoneID("bip01_r_upperarm");
        const u16 sb[4] = {spine0_bone, spine1_bone, shoulder_bone, head_bone};
        if (lu != BI_NONE && ru != BI_NONE)
        {
            Fmatrix bl, br;
            bl.invert(V->LL_GetData(lu).m2b_transform);
            br.invert(V->LL_GetData(ru).m2b_transform);
            Fvector side, up_, f;
            side.sub(br.c, bl.c);
            up_.set(0.f, 1.f, 0.f);
            f.crossproduct(side, up_);
            f.y = 0.f;
            f.normalize_safe();
            // which way is the front: where the feet point, foot -> toe (take 23: +z taken for it turned the chest and
            // the head round to the back - the skeleton's bind pose faces -z)
            const u16 ft = V->LL_BoneID("bip01_l_foot"), te = V->LL_BoneID("bip01_l_toe0");
            Fvector toe_dir;
            toe_dir.set(0.f, 0.f, -1.f);
            if (ft != BI_NONE && te != BI_NONE)
            {
                Fmatrix bf, bt;
                bf.invert(V->LL_GetData(ft).m2b_transform);
                bt.invert(V->LL_GetData(te).m2b_transform);
                toe_dir.sub(bt.c, bf.c);
                Msg("portal-mod E38: foot -> toe (bind) [%.2f %.2f %.2f]", toe_dir.x, toe_dir.y, toe_dir.z);
            }
            if (f.x * toe_dir.x + f.z * toe_dir.z < 0.f)
                f.invert();
            for (int i = 0; i < 4; ++i)
                if (sb[i] != BI_NONE)
                    V->LL_GetData(sb[i]).m2b_transform.transform_dir(m_spine_fwd[i], f);
            Msg("portal-mod E38: chest forward (bind) [%.2f %.2f %.2f]", f.x, f.y, f.z);
        }
    }
"""),
])

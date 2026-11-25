"""portal-mod engine patch E43: a two-handed grip in the third person - each wrist on its own point, the elbows bent,
the hands turned onto the object, the fingers curled (the T-800 video, 2026-11-23).

User (the Mi-24 nose gun take 12, frame by frame from the squat): "he bends unnaturally - neither a robot nor a human
can bend like that, the frame would not let him; and the hands lie on the gun unevenly, a little through it". What the
frames showed:
  - E36's two-arm aim only turns each arm straight at one point: both wrists met at the gun's middle (0.02-0.12 m apart,
    one hand through the other), the gloves' fingers in the barrels; a point closer than an arm's length (S4: the gun
    carried at the waist) threw the straight arms past it - the gun over the head;
  - E38's spine yaw toward that point, almost under the chest, swung from side to side (each spine bone turned up to
    70 degrees): the torso twisted round while it bent.
Now level.actor_tp_grip(on, r_wrist, l_wrist, elbow_out) puts the wrists on two points (world) with two-bone IK per
arm: the upper arm turned to the elbow's place (the arm's two lengths from the skeleton's bind pose, the elbow bent in
the plane toward a pole out from the chest, back and down - elbow_out weights the out), then rolled about itself so the
animated elbow's bend lies in that plane (the forearm's animated turn from the frame before), the forearm turned to the
wrist point. level.actor_tp_grip_hands(r_fingers, r_normal, l_fingers, l_normal, r_curl, l_curl) turns each hand: its
knuckle axis (wrist -> the middle of finger1 and finger2's roots) along r_fingers (a zero vector: along the forearm,
the wrist straight), its knuckle normal ((knuckle axis) x (finger1 -> finger2)) toward r_normal; finger1/finger2's three
joints each curled by r_curl rad toward that normal (negative: the other way). Which side of the hand that normal is -
the palm or the back - the script finds from the bones. While the grip is on E36's aim, E38's spine yaw and E39's
mirror are off (the left arm's bones keep E39's callback, which hands them to the grip).
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E43"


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
    ("""    Fvector m_tp_chest_lat{}; // the chest's left-right axis in bip01_spine2's own frame
""", "after", """    // portal-mod E43: a two-handed grip - each wrist on its point (two-bone IK), the hands turned onto the object, the
    // fingers curled; E36's aim, E38's spine yaw and E39's mirror off meanwhile (side 0 the right arm, 1 the left)
    void portal_mod_tp_grip(bool on, const Fvector& r, const Fvector& l, float elbow_out);
    void portal_mod_tp_grip_hands(const Fvector& rf, const Fvector& rn, const Fvector& lf, const Fvector& ln, float rc, float lc);
    void portal_grip_setup(IKinematics* V);
    void portal_grip_upper(CBoneInstance* B, int s);
    void portal_grip_fore(CBoneInstance* B, int s);
    void portal_grip_hand(CBoneInstance* B, int s);
    void portal_grip_finger(CBoneInstance* B, int s);
    struct SPortalGrip
    {
        CActor* actor;
        u16 bone;
        u8 side, kind; // kind 0 the hand, 1 a finger joint
    };
    static void GripBoneCallback(CBoneInstance*);
    SPortalGrip m_grip_cb[8]{};
    u16 m_grip_cb_n{};
    bool m_tp_grip{};
    Fvector m_grip_pt[2]{};
    Fvector m_grip_fing[2]{};
    Fvector m_grip_palm[2]{};
    float m_grip_curl[2]{};
    float m_grip_out{0.7f};
    Fmatrix m_grip_fore_local[2]{}; // the forearm's animated turn in its upper arm's frame (the frame before)
    bool m_grip_fore_ok[2]{};
    float m_grip_len[2][2]{}; // the upper arm's and the forearm's lengths (bind pose)
    u16 m_grip_bone[2][3]{{BI_NONE, BI_NONE, BI_NONE}, {BI_NONE, BI_NONE, BI_NONE}}; // upper arm, forearm, hand
    u16 m_grip_fing_bone[2][6]{{BI_NONE, BI_NONE, BI_NONE, BI_NONE, BI_NONE, BI_NONE}, {BI_NONE, BI_NONE, BI_NONE, BI_NONE, BI_NONE, BI_NONE}};
    Fvector m_grip_hand_ax[2]{}; // the knuckle axis in the hand's own frame
    Fvector m_grip_hand_n[2]{};  // the knuckle normal (knuckle axis x finger1 -> finger2) in the hand's own frame
"""),
])

GRIP_CODE = """// portal-mod E43: a matrix's axes turned about the unit axis ax by ang (about its own origin)
static void portal_turn_axes(Fmatrix& M, const Fvector& ax, float ang)
{
    const float ca = _cos(ang), sa = _sin(ang);
    for (Fvector* v : {&M.i, &M.j, &M.k})
    {
        Fvector kxv, r;
        kxv.crossproduct(ax, *v);
        const float kd = ax.dotproduct(*v);
        r.set(*v).mul(ca).mad(kxv, sa).mad(ax, kd * (1.f - ca));
        v->set(r);
    }
}

// portal-mod E43: the least turn of M's axes taking the unit vector cur to the unit vector want
static void portal_turn_to(Fmatrix& M, const Fvector& cur, const Fvector& want)
{
    Fvector ax;
    ax.crossproduct(cur, want);
    const float s = ax.magnitude(), c = cur.dotproduct(want);
    if (s < 1e-6f)
        return;
    ax.div(s);
    portal_turn_axes(M, ax, atan2f(s, c));
}

// portal-mod E43: the upper arm turned to the elbow's place for the wrist's point, then rolled about itself so the
// forearm's animated bend lies in the arm's plane
void CActor::portal_grip_upper(CBoneInstance* B, int s)
{
    const float L1 = m_grip_len[s][0], L2 = m_grip_len[s][1];
    if (L1 < 0.05f || L2 < 0.05f)
        return;
    Fmatrix& M = B->mTransform;
    Fmatrix inv;
    inv.invert(XFORM());
    Fvector T, D;
    inv.transform_tiny(T, m_grip_pt[s]);
    D.sub(T, M.c);
    float d = D.magnitude();
    if (d < 0.05f)
        return;
    D.div(d);
    d = _max(_min(d, L1 + L2 - 0.002f), _abs(L1 - L2) + 0.01f);
    const float ca = _max(-1.f, _min(1.f, (L1 * L1 + d * d - L2 * L2) / (2.f * L1 * d)));
    const float sa = _sqrt(_max(0.f, 1.f - ca * ca));
    // the pole: out from the chest (this shoulder's side), back, down
    Fvector out, fwd;
    out.set(s == 0 ? 1.f : -1.f, 0.f, 0.f);
    fwd.set(0.f, 0.f, -1.f);
    IKinematics* K = smart_cast<IKinematics*>(Visual());
    if (K && m_tp_chest != BI_NONE)
    {
        const Fmatrix& C = K->LL_GetTransform(m_tp_chest);
        C.transform_dir(fwd, m_spine_fwd[2]);
        fwd.y = 0.f;
        fwd.normalize_safe();
        Fvector o;
        o.sub(M.c, C.c);
        o.y = 0.f;
        o.mad(fwd, -o.dotproduct(fwd));
        if (o.square_magnitude() > 1e-4f)
            out.set(o).normalize();
    }
    Fvector pole, perp;
    pole.set(out).mul(m_grip_out).mad(fwd, -0.5f);
    pole.y -= 0.35f;
    perp.set(pole).mad(D, -pole.dotproduct(D));
    if (perp.square_magnitude() < 1e-6f)
        perp.set(out).mad(D, -out.dotproduct(D));
    if (perp.square_magnitude() < 1e-6f)
        return;
    perp.normalize();
    Fvector u, cur;
    u.set(D).mul(ca).mad(perp, sa);
    M.transform_dir(cur, s == 0 ? m_arm_axis[0] : m_larm_axis[0]);
    cur.normalize_safe();
    portal_turn_to(M, cur, u);
    if (!m_grip_fore_ok[s])
        return;
    Fvector fl, f, E, w, fp, wp;
    m_grip_fore_local[s].transform_dir(fl, s == 0 ? m_arm_axis[1] : m_larm_axis[1]);
    M.transform_dir(f, fl);
    E.set(M.c).mad(u, L1);
    w.sub(T, E);
    w.normalize_safe();
    fp.set(f).mad(u, -f.dotproduct(u));
    wp.set(w).mad(u, -w.dotproduct(u));
    if (fp.magnitude() < 0.15f || wp.magnitude() < 0.15f) // (a straight arm has no bend plane)
        return;
    fp.normalize();
    wp.normalize();
    Fvector cx;
    cx.crossproduct(fp, wp);
    portal_turn_axes(M, u, atan2f(cx.dotproduct(u), fp.dotproduct(wp)));
}

// portal-mod E43: the forearm turned to the wrist's point (its animated turn kept for the next frame's roll)
void CActor::portal_grip_fore(CBoneInstance* B, int s)
{
    Fmatrix& M = B->mTransform;
    IKinematics* K = smart_cast<IKinematics*>(Visual());
    if (K && m_grip_bone[s][0] != BI_NONE)
    {
        Fmatrix ui;
        ui.invert(K->LL_GetTransform(m_grip_bone[s][0]));
        m_grip_fore_local[s].mul_43(ui, M);
        m_grip_fore_ok[s] = true;
    }
    Fmatrix inv;
    inv.invert(XFORM());
    Fvector T, cur, w;
    inv.transform_tiny(T, m_grip_pt[s]);
    w.sub(T, M.c);
    if (w.magnitude() < 0.03f)
        return;
    w.normalize();
    M.transform_dir(cur, s == 0 ? m_arm_axis[1] : m_larm_axis[1]);
    cur.normalize_safe();
    portal_turn_to(M, cur, w);
}

// portal-mod E43: the hand turned: its knuckle axis along the script's finger way (none: along the forearm), its
// knuckle normal toward the script's normal
void CActor::portal_grip_hand(CBoneInstance* B, int s)
{
    if (m_grip_palm[s].square_magnitude() < EPS || m_grip_hand_ax[s].square_magnitude() < EPS)
        return;
    Fmatrix& M = B->mTransform;
    Fmatrix inv;
    inv.invert(XFORM());
    Fvector a, n, b, bl;
    if (m_grip_fing[s].square_magnitude() > EPS)
        inv.transform_dir(a, m_grip_fing[s]);
    else
    {
        IKinematics* K = smart_cast<IKinematics*>(Visual());
        if (!K || m_grip_bone[s][1] == BI_NONE)
            return;
        K->LL_GetTransform(m_grip_bone[s][1]).transform_dir(a, s == 0 ? m_arm_axis[1] : m_larm_axis[1]);
    }
    inv.transform_dir(n, m_grip_palm[s]);
    a.normalize_safe();
    n.mad(a, -n.dotproduct(a));
    if (n.square_magnitude() < 1e-6f)
        return;
    n.normalize();
    b.crossproduct(n, a);
    const Fvector& al = m_grip_hand_ax[s];
    const Fvector& nl = m_grip_hand_n[s];
    bl.crossproduct(nl, al);
    M.i.set(a).mul(al.x).mad(n, nl.x).mad(b, bl.x);
    M.j.set(a).mul(al.y).mad(n, nl.y).mad(b, bl.y);
    M.k.set(a).mul(al.z).mad(n, nl.z).mad(b, bl.z);
}

// portal-mod E43: a finger joint curled about the hand's knuckle line (each joint of the finger adds its turn)
void CActor::portal_grip_finger(CBoneInstance* B, int s)
{
    if (_abs(m_grip_curl[s]) < 1e-3f || m_grip_bone[s][2] == BI_NONE)
        return;
    IKinematics* K = smart_cast<IKinematics*>(Visual());
    if (!K)
        return;
    Fvector bl, b;
    bl.crossproduct(m_grip_hand_n[s], m_grip_hand_ax[s]);
    K->LL_GetTransform(m_grip_bone[s][2]).transform_dir(b, bl);
    if (b.square_magnitude() < EPS)
        return;
    b.normalize();
    portal_turn_axes(B->mTransform, b, -m_grip_curl[s]); // (about (normal x axis) by -curl: toward the normal)
}

void CActor::GripBoneCallback(CBoneInstance* B)
{
    auto* g = static_cast<SPortalGrip*>(B->callback_param());
    CActor* A = g->actor;
    if (!A->m_tp_grip)
        return;
    if (g->kind == 0)
        A->portal_grip_hand(B, g->side);
    else
        A->portal_grip_finger(B, g->side);
}

void CActor::portal_mod_tp_grip(bool on, const Fvector& r, const Fvector& l, float elbow_out)
{
    m_tp_grip = on;
    m_grip_pt[0] = r;
    m_grip_pt[1] = l;
    m_grip_out = elbow_out;
    if (on)
        m_tp_dual = false;
}

void CActor::portal_mod_tp_grip_hands(const Fvector& rf, const Fvector& rn, const Fvector& lf, const Fvector& ln, float rc, float lc)
{
    m_grip_fing[0] = rf;
    m_grip_palm[0] = rn;
    m_grip_fing[1] = lf;
    m_grip_palm[1] = ln;
    m_grip_curl[0] = rc;
    m_grip_curl[1] = lc;
}

"""

patch("xrGame/ActorAnimation.cpp", [
    ("""void CActor::ArmAimUpperCallback(CBoneInstance* B)
{
    CActor* A = static_cast<CActor*>(B->callback_param());
""", "after", """    if (A->m_tp_grip) // portal-mod E43
    {
        A->portal_grip_upper(B, 0);
        return;
    }
"""),
    ("""void CActor::ArmAimForeCallback(CBoneInstance* B)
{
    CActor* A = static_cast<CActor*>(B->callback_param());
""", "after", """    if (A->m_tp_grip) // portal-mod E43
    {
        A->portal_grip_fore(B, 0);
        return;
    }
"""),
    ("""    auto* m = static_cast<SPortalMirror*>(B->callback_param());
    CActor* A = m->actor;
""", "after", """    if (A->m_tp_grip) // portal-mod E43: the left arm's bones go to the grip instead
    {
        if (m->l == A->m_grip_bone[1][0])
            A->portal_grip_upper(B, 1);
        else if (m->l == A->m_grip_bone[1][1])
            A->portal_grip_fore(B, 1);
        else if (m->l == A->m_grip_bone[1][2])
            A->portal_grip_hand(B, 1);
        else
            for (u16 f : A->m_grip_fing_bone[1])
                if (f == m->l)
                {
                    A->portal_grip_finger(B, 1);
                    break;
                }
        return;
    }
"""),
    ("""void CActor::portal_mod_tp_dual(bool on, const Fvector& target)
""", "before", GRIP_CODE),
])

SETUP_CODE = """
// portal-mod E43: the grip's bones: the arms' lengths, the hands' knuckle frames, the right hand's and fingers' callbacks
// (the left ones are E39's mirror bones - its callback hands them over)
void CActor::portal_grip_setup(IKinematics* V)
{
    m_grip_cb_n = 0;
    for (int s = 0; s < 2; ++s)
    {
        const char* sd = s == 0 ? "r" : "l";
        string64 nm;
        auto id = [&](const char* b) {
            xr_sprintf(nm, "bip01_%s_%s", sd, b);
            return V->LL_BoneID(nm);
        };
        m_grip_bone[s][0] = id("upperarm");
        m_grip_bone[s][1] = id("forearm");
        m_grip_bone[s][2] = id("hand");
        const char* fn[6] = {"finger1", "finger11", "finger12", "finger2", "finger21", "finger22"};
        for (int k = 0; k < 6; ++k)
            m_grip_fing_bone[s][k] = id(fn[k]);
        m_grip_len[s][0] = m_grip_len[s][1] = 0.f;
        m_grip_hand_ax[s].set(0.f, 0.f, 0.f);
        m_grip_fore_ok[s] = false;
        const u16 ua = m_grip_bone[s][0], fa = m_grip_bone[s][1], hb = m_grip_bone[s][2];
        if (ua == BI_NONE || fa == BI_NONE || hb == BI_NONE)
            continue;
        m_grip_len[s][0] = V->LL_GetData(fa).bind_transform.c.magnitude();
        m_grip_len[s][1] = V->LL_GetData(hb).bind_transform.c.magnitude();
        const u16 f1 = m_grip_fing_bone[s][0], f2 = m_grip_fing_bone[s][3];
        if (f1 != BI_NONE && f2 != BI_NONE && V->LL_GetData(f1).GetParentID() == hb && V->LL_GetData(f2).GetParentID() == hb)
        {
            const Fvector& c1 = V->LL_GetData(f1).bind_transform.c;
            const Fvector& c2 = V->LL_GetData(f2).bind_transform.c;
            Fvector ax, lat, n;
            ax.add(c1, c2).mul(0.5f);
            const float knuckles = ax.magnitude();
            ax.normalize_safe();
            lat.sub(c2, c1);
            n.crossproduct(ax, lat);
            n.normalize_safe();
            m_grip_hand_ax[s] = ax;
            m_grip_hand_n[s] = n;
            Msg("portal-mod E43: %s arm %.3f + %.3f m, wrist -> knuckles %.3f m, finger1 %.3f + %.3f, knuckle axis [%.2f %.2f %.2f] normal [%.2f %.2f %.2f]",
                sd, m_grip_len[s][0], m_grip_len[s][1], knuckles,
                m_grip_fing_bone[s][1] != BI_NONE ? V->LL_GetData(m_grip_fing_bone[s][1]).bind_transform.c.magnitude() : 0.f,
                m_grip_fing_bone[s][2] != BI_NONE ? V->LL_GetData(m_grip_fing_bone[s][2]).bind_transform.c.magnitude() : 0.f,
                ax.x, ax.y, ax.z, n.x, n.y, n.z);
        }
        else
            Msg("! portal-mod E43: %s hand: finger1/finger2 not on the hand - no hand turn", sd);
        if (s == 0) // the right hand and fingers (no other callback on them)
        {
            auto add = [&](u16 b, u8 kind) {
                if (b == BI_NONE || m_grip_cb_n >= 8)
                    return;
                SPortalGrip& g = m_grip_cb[m_grip_cb_n++];
                g.actor = this;
                g.bone = b;
                g.side = 0;
                g.kind = kind;
                V->LL_GetBoneInstance(b).set_callback(bctCustom, GripBoneCallback, &g);
            };
            add(hb, 0);
            for (int k = 0; k < 6; ++k)
                add(m_grip_fing_bone[0][k], 1);
        }
    }
}
"""

patch("xrGame/Actor_Network.cpp", [
    ("""    }
}
void CActor::ResetCallbacks()
{""", "replace", """    }
    portal_grip_setup(V); // portal-mod E43
}
void CActor::ResetCallbacks()
{"""),
    ("""    for (u16 i = 0; i < m_tp_mirror_n; ++i) // portal-mod E39
        if (m_tp_mirror[i].l < V->LL_BoneCount())
            V->LL_GetBoneInstance(m_tp_mirror[i].l).reset_callback();
    m_tp_mirror_n = 0;
""", "after", """    for (u16 i = 0; i < m_grip_cb_n; ++i) // portal-mod E43
        if (m_grip_cb[i].bone < V->LL_BoneCount())
            V->LL_GetBoneInstance(m_grip_cb[i].bone).reset_callback();
    m_grip_cb_n = 0;
"""),
    ("""void CActor::OnChangeVisual()
{""", "before", SETUP_CODE.lstrip("\n") + "\n"),
])

patch("xrGame/level_script.cpp", [
    ("""static void portal_fly_actor(Fvector v) // portal-mod E17""", "before", """// portal-mod E43: a two-handed grip in the third person: the wrists on r and l (world), the elbows bent out by elbow_out
static void actor_tp_grip(bool on, Fvector r, Fvector l, float elbow_out)
{
    if (CActor* a = Actor())
        a->portal_mod_tp_grip(on, r, l, elbow_out);
}

// portal-mod E43: the grip's hands: knuckle axes (a zero vector: along the forearm), knuckle normals, finger curls (rad)
static void actor_tp_grip_hands(Fvector rf, Fvector rn, Fvector lf, Fvector ln, float rc, float lc)
{
    if (CActor* a = Actor())
        a->portal_mod_tp_grip_hands(rf, rn, lf, ln, rc, lc);
}

"""),
    ("""            def("portal_pose_object", &portal_pose_object), // portal-mod E41
""", "after", """            def("actor_tp_grip", &actor_tp_grip), def("actor_tp_grip_hands", &actor_tp_grip_hands), // portal-mod E43
"""),
])

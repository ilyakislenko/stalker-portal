"""portal-mod engine patch E39: the left arm a mirror image of the right in the third-person two-gun pose (the T-800
video, 2026-11-18).

User (watching the agr_ak2 take): "with the pistols in the third person one hand holds its pistol properly, the grip in
the palm; the other has its palm turned up, the pistol pushed into the palm, fingers spread - just mirror the right hand
onto it, an exact mirror image". E36 only aimed the left upper arm and forearm at the point: the forearm kept the
animation's roll (a rifle's fore-end grip, palm up) and the hand and fingers their fore-end pose; the second gun was the
right one moved by right hand -> left hand, same turn.
Now, while the pose is on (m_tp_dual):
  - every bone of the left arm with a right twin (bip01_l_clavicle, upperarm, forearm, hand, finger*) takes the turn of
    its twin reflected across the chest's middle plane (bip01_spine2's left-right axis, so E38's turned chest is the
    mirror), times q - the bind pose's own left/right axis flip, inv(right bind) x mirror(model x) x left bind, snapped
    to signed axes. Only the turn: each bone's place comes from its parent, so the arm ends up the right arm's mirror
    image (the right arm is E36's, aimed at the point);
  - the second gun is the right gun's mirror image across the same plane (its axes reflected, its own x flipped back to
    a proper turn), placed off the left hand as the right gun is off the right hand, reflected.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E39"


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
    ("""    Fvector m_spine_fwd[4]{}; // portal-mod E38: the chest's forward in bip01_spine/spine1/spine2/head's own frames
""", "after", """    // portal-mod E39: the left arm a mirror image of the right while the two-gun pose is on
    struct SPortalMirror
    {
        CActor* actor;
        u16 l, r;  // the left bone, its right twin
        Fmatrix q; // the bind pose's left/right axis flip (signed axes)
    };
    static void TpMirrorCallback(CBoneInstance*);
    SPortalMirror m_tp_mirror[32]{};
    u16 m_tp_mirror_n{};
    u16 m_tp_chest{BI_NONE};
    Fvector m_tp_chest_lat{}; // the chest's left-right axis in bip01_spine2's own frame
"""),
])

patch("xrGame/ActorAnimation.cpp", [
    ("""void CActor::portal_mod_tp_dual(bool on, const Fvector& target)
{""", "before", """// portal-mod E39: a left-arm bone turned to its right twin's turn reflected across the chest's middle plane, times the
// bind pose's axis flip q; its place stays (from its parent), so the arm comes out the right arm's mirror image
void CActor::TpMirrorCallback(CBoneInstance* B)
{
    auto* m = static_cast<SPortalMirror*>(B->callback_param());
    CActor* A = m->actor;
    if (!A->m_tp_dual || A->m_tp_chest == BI_NONE)
        return;
    IKinematics* K = smart_cast<IKinematics*>(A->Visual());
    if (!K)
        return;
    Fvector n;
    K->LL_GetTransform(A->m_tp_chest).transform_dir(n, A->m_tp_chest_lat);
    if (n.square_magnitude() < EPS)
        return;
    n.normalize();
    Fmatrix H; // reflection across the plane with normal n
    H.identity();
    H.i.set(1.f - 2.f * n.x * n.x, -2.f * n.y * n.x, -2.f * n.z * n.x);
    H.j.set(-2.f * n.x * n.y, 1.f - 2.f * n.y * n.y, -2.f * n.z * n.y);
    H.k.set(-2.f * n.x * n.z, -2.f * n.y * n.z, 1.f - 2.f * n.z * n.z);
    Fmatrix HR, HRQ;
    HR.mul_43(H, K->LL_GetTransform(m->r));
    HRQ.mul_43(HR, m->q);
    Fmatrix& M = B->mTransform;
    M.i.set(HRQ.i);
    M.j.set(HRQ.j);
    M.k.set(HRQ.k);
}

"""),
])

patch("xrGame/Actor_Network.cpp", [
    ("""        V->LL_GetBoneInstance(lua).set_callback(bctCustom, LArmAimUpperCallback, this);
        V->LL_GetBoneInstance(lfa).set_callback(bctCustom, LArmAimForeCallback, this);
    }
}
""", "replace", """        V->LL_GetBoneInstance(lua).set_callback(bctCustom, LArmAimUpperCallback, this);
        V->LL_GetBoneInstance(lfa).set_callback(bctCustom, LArmAimForeCallback, this);
    }
    // portal-mod E39: the left arm's bones with a right twin mirror it while the two-gun pose is on (over E36's aim)
    m_tp_mirror_n = 0;
    m_tp_chest = V->LL_BoneID("bip01_spine2");
    if (m_tp_chest != BI_NONE)
    {
        V->LL_GetData(m_tp_chest).m2b_transform.transform_dir(m_tp_chest_lat, Fvector().set(1.f, 0.f, 0.f));
        m_tp_chest_lat.normalize_safe();
        Fmatrix H0;
        H0.identity();
        H0.i.x = -1.f;
        float worst = 1.f;
        for (u16 id = 0; id < V->LL_BoneCount() && m_tp_mirror_n < 32; ++id)
        {
            const char* nm = V->LL_BoneName(id);
            if (!nm || strncmp(nm, "bip01_l_", 8) != 0)
                continue;
            if (!strstr(nm, "clavicle") && !strstr(nm, "upperarm") && !strstr(nm, "forearm") && !strstr(nm, "hand") && !strstr(nm, "finger"))
                continue;
            string128 rn;
            xr_sprintf(rn, "bip01_r_%s", nm + 8);
            const u16 r = V->LL_BoneID(rn);
            if (r == BI_NONE)
                continue;
            Fmatrix bl, q0, q;
            bl.invert(V->LL_GetData(id).m2b_transform);
            q0.mul_43(V->LL_GetData(r).m2b_transform, H0);
            q.mul_43(q0, bl);
            for (Fvector* c : {&q.i, &q.j, &q.k}) // snapped to the nearest signed axis
            {
                const float ax = _abs(c->x), ay = _abs(c->y), az = _abs(c->z);
                worst = _min(worst, _max(ax, _max(ay, az)));
                if (ax >= ay && ax >= az)
                    c->set(c->x > 0.f ? 1.f : -1.f, 0.f, 0.f);
                else if (ay >= az)
                    c->set(0.f, c->y > 0.f ? 1.f : -1.f, 0.f);
                else
                    c->set(0.f, 0.f, c->z > 0.f ? 1.f : -1.f);
            }
            q.c.set(0.f, 0.f, 0.f);
            SPortalMirror& m = m_tp_mirror[m_tp_mirror_n++];
            m.actor = this;
            m.l = id;
            m.r = r;
            m.q = q;
            V->LL_GetBoneInstance(id).set_callback(bctCustom, TpMirrorCallback, &m);
            Msg("portal-mod E39: %s <- %s q [%+.0f %+.0f %+.0f] [%+.0f %+.0f %+.0f] [%+.0f %+.0f %+.0f]", nm, rn, q.i.x, q.i.y, q.i.z,
                q.j.x, q.j.y, q.j.z, q.k.x, q.k.y, q.k.z);
        }
        Fmatrix hl, hr;
        if (lhb != BI_NONE && hb != BI_NONE)
        {
            hl.invert(V->LL_GetData(lhb).m2b_transform);
            hr.invert(V->LL_GetData(hb).m2b_transform);
            Msg("portal-mod E39: %u mirrored bones, worst axis fit %.3f; bind hands L [%.3f %.3f %.3f] R [%.3f %.3f %.3f], chest axis [%.2f %.2f %.2f]",
                m_tp_mirror_n, worst, hl.c.x, hl.c.y, hl.c.z, hr.c.x, hr.c.y, hr.c.z, m_tp_chest_lat.x, m_tp_chest_lat.y, m_tp_chest_lat.z);
        }
    }
}
"""),
    ("""    for (const char* b : {"bip01_r_upperarm", "bip01_r_forearm", "bip01_l_upperarm", "bip01_l_forearm"}) // portal-mod E34, E36
        if (const u16 id = V->LL_BoneID(b); id != BI_NONE)
            V->LL_GetBoneInstance(id).reset_callback();
""", "after", """    for (u16 i = 0; i < m_tp_mirror_n; ++i) // portal-mod E39
        if (m_tp_mirror[i].l < V->LL_BoneCount())
            V->LL_GetBoneInstance(m_tp_mirror[i].l).reset_callback();
    m_tp_mirror_n = 0;
"""),
])

patch("xrGame/Weapon.cpp", [
    ("""            Fvector r, l;
            pA->XFORM().transform_tiny(r, K->LL_GetTransform(pA->m_tp_dual_hand[0]).c);
            pA->XFORM().transform_tiny(l, K->LL_GetTransform(pA->m_tp_dual_hand[1]).c);
            Fmatrix m2 = XFORM();
            m2.c.add(Fvector().sub(l, r));
""", "replace", """            // portal-mod E39: the right gun's mirror image across the chest's middle plane (axes reflected, the gun's own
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
"""),
])

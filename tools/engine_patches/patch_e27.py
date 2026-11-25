"""portal-mod engine patch E27: dual wield, alternate fire - two pistols fire one after the other, as in the films (the
T-800 video, user 2026-11-16: "if two pistols, fire them fast in turn like in action movies, not both at once; with
rifles both barrels at once").

E26 draws the one HUD model twice (as it is and mirrored), so both guns play every animation together - right for two
rifles fired at once, wrong for pistols fired in turn. With level.hud_dual_alt(true) (and dual on) the other hand gets
its own copy of the HUD model (a second instance of the same visual: its own bones and animation), and every shot
hands over: the live model (the one the weapon drives) fires from the other hand each time - the HUD swaps which
transform it draws the live model and the copy with - while the copy takes over the previous shot where it was (the
same motion at the same elapsed time) and settles back into idle when it ends. The shot's fire point (the muzzle
flash, the smoke, the shell) is taken from the hand that fired: the mirrored transform when swapped. The bullet itself
comes from the camera in first person, as always.
Lua: level.hud_dual_alt(bool), level.hud_dual_swapped() -> bool. Separate-hands HUD items (item_visual) keep E26's
together mode. Needs E26 + E26b.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E27"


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
    ("    Fmatrix m_item_transform_dual; // portal-mod E26: its mirror image (dual wield)", "after",
     """
    // portal-mod E27: alternate fire - the other hand's own copy of the model, and the last shot it takes over
    IKinematics* m_dual_model{};
    MotionID m_dual_last_motion;
    float m_dual_last_t{}, m_dual_last_speed{1.f}, m_dual_idle_at{};
    u32 m_dual_upd_frame{u32(-1)};
    void calc_dual_transform();
    void dual_copy_sync(bool want);
    MotionID dual_idle_motion();
    bool dual_swapped() const;"""),
])

patch("xrGame/player_hud.cpp", [
    # ---- the flags, the helpers
    ("""static Fvector hud_dual_reflect(const Fvector& v, const Fvector& n)
{
    Fvector r;
    r.mad(v, n, -2.f * v.dotproduct(n));
    return r;
}
""", "after",
     """
// portal-mod E27: alternate fire (two pistols in turn): the other hand has its own copy, the live model swaps hands
bool g_hud_dual_alt = false;
bool g_hud_dual_swap = false;

static void hud_dual_fold_set(IKinematics* k, bool on)
{
    const u16 lc = k->LL_BoneID("bip01_l_clavicle");
    if (lc == BI_NONE)
        return;
    CBoneInstance& bi = k->LL_GetBoneInstance(lc);
    if (on && bi.callback() != hud_dual_fold)
        bi.set_callback(bctCustom, hud_dual_fold, nullptr, FALSE);
    else if (!on && bi.callback() == hud_dual_fold)
        bi.reset_callback();
}

// plays motion m on every partition from t seconds of real time in (t < 0: from the start); returns the real seconds left
static float hud_dual_play(IKinematics* k, const MotionID& m, float speed, float t)
{
    IKinematicsAnimated* ka = k->dcast_PKinematicsAnimated();
    if (!ka || !m.valid())
        return 0.f;
    float left = 0.f;
    const u16 pc = ka->partitions().count();
    for (u16 pid = 0; pid < pc; ++pid)
    {
        CBlend* B = ka->PlayCycle(pid, m, FALSE);
        if (!B)
            continue;
        B->speed *= speed;
        if (t > 0.f)
            B->timeCurrent = _min(t * B->speed, _max(0.f, B->timeTotal - 0.01f));
        if (B->speed > 0.f)
            left = _max(left, (B->timeTotal - B->timeCurrent) / B->speed);
    }
    k->CalculateBones_Invalidate();
    return left;
}

bool attachable_hud_item::dual_swapped() const { return g_hud_dual && g_hud_dual_alt && g_hud_dual_swap && m_attach_place_idx == 0 && m_dual_model; }

void attachable_hud_item::calc_dual_transform()
{
    // the HUD is drawn with the camera at the origin: reflect across the plane through it normal to its right
    Fvector n = Device.vCameraRight;
    n.normalize_safe();
    m_item_transform_dual.i = hud_dual_reflect(m_item_transform.i, n);
    m_item_transform_dual.j = hud_dual_reflect(m_item_transform.j, n);
    m_item_transform_dual.k = hud_dual_reflect(m_item_transform.k, n);
    m_item_transform_dual.c = hud_dual_reflect(m_item_transform.c, n);
    m_item_transform_dual._14_ = m_item_transform._14_;
    m_item_transform_dual._24_ = m_item_transform._24_;
    m_item_transform_dual._34_ = m_item_transform._34_;
    m_item_transform_dual._44_ = m_item_transform._44_;
}

MotionID attachable_hud_item::dual_idle_motion()
{
    MotionID m;
    IKinematicsAnimated* ka = m_dual_model ? m_dual_model->dcast_PKinematicsAnimated() : nullptr;
    if (!ka)
        return m;
    for (const char* alias : {"anm_idle", "anim_idle"})
    {
        player_hud_motion* anm = m_hand_motions.find_motion(alias);
        if (anm && anm->m_animations.size())
        {
            m = ka->ID_Cycle_Safe(anm->m_animations[0].name);
            if (m.valid())
                return m;
        }
    }
    return ka->ID_Cycle_Safe("idle");
}

// the copy made (idle, its left arm folded) or let go; once a frame its animation goes on
void attachable_hud_item::dual_copy_sync(bool want)
{
    if (want && !m_dual_model && !m_has_separated_hands)
    {
        ::Render->hud_loading = true;
        m_dual_model = smart_cast<IKinematics*>(::Render->model_Create(m_visual_name.c_str()));
        ::Render->hud_loading = false;
        if (m_dual_model)
        {
            m_dual_model->dcast_RenderVisual()->MarkAsHot(false);
            hud_dual_fold_set(m_dual_model, true);
            hud_dual_play(m_dual_model, dual_idle_motion(), 1.f, -1.f);
            m_dual_idle_at = 0.f;
        }
        Msg("portal-mod E27: dual copy of [%s] %s", m_visual_name.c_str(), m_dual_model ? "made" : "FAILED");
    }
    else if (!want && m_dual_model)
    {
        IRenderVisual* v = m_dual_model->dcast_RenderVisual();
        ::Render->model_Delete(v);
        m_dual_model = nullptr;
        m_dual_last_motion.invalidate();
        g_hud_dual_swap = false;
    }
    if (m_dual_model && m_dual_upd_frame != Device.dwFrame)
    {
        m_dual_upd_frame = Device.dwFrame;
        if (m_dual_idle_at > 0.f && Device.fTimeGlobal >= m_dual_idle_at)
        {
            hud_dual_play(m_dual_model, dual_idle_motion(), 1.f, -1.f);
            m_dual_idle_at = 0.f;
        }
        IKinematicsAnimated* ka = m_dual_model->dcast_PKinematicsAnimated();
        if (ka)
            ka->UpdateTracks();
        m_dual_model->CalculateBones_Invalidate();
        m_dual_model->CalculateBones(TRUE);
    }
}
"""),
    # ---- render: the live model and the copy, each on its hand
    ("""    const bool dual = g_hud_dual && m_attach_place_idx == 0;
    const u16 lc = m_model->LL_BoneID("bip01_l_clavicle");
    if (lc != BI_NONE)
    {
        CBoneInstance& bi = m_model->LL_GetBoneInstance(lc);
        if (dual && bi.callback() != hud_dual_fold)
            bi.set_callback(bctCustom, hud_dual_fold, nullptr, FALSE);
        else if (!dual && bi.callback() == hud_dual_fold)
            bi.reset_callback();
    }
    ::Render->add_Visual(context_id, root, m_model->dcast_RenderVisual(), m_item_transform);
    if (dual)
    {
        // the HUD is drawn with the camera at the origin: reflect across the plane through it normal to its right
        Fvector n = Device.vCameraRight;
        n.normalize_safe();
        m_item_transform_dual.i = hud_dual_reflect(m_item_transform.i, n);
        m_item_transform_dual.j = hud_dual_reflect(m_item_transform.j, n);
        m_item_transform_dual.k = hud_dual_reflect(m_item_transform.k, n);
        m_item_transform_dual.c = hud_dual_reflect(m_item_transform.c, n);
        m_item_transform_dual._14_ = m_item_transform._14_;
        m_item_transform_dual._24_ = m_item_transform._24_;
        m_item_transform_dual._34_ = m_item_transform._34_;
        m_item_transform_dual._44_ = m_item_transform._44_;
        extern bool g_r_dsgraph_dup_ok; // portal-mod E26b: the render graph takes a visual once a pass otherwise
        g_r_dsgraph_dup_ok = true;
        ::Render->add_Visual(context_id, root, m_model->dcast_RenderVisual(), m_item_transform_dual);
        g_r_dsgraph_dup_ok = false;
    }""", "replace",
     """    const bool dual = g_hud_dual && m_attach_place_idx == 0;
    hud_dual_fold_set(m_model, dual);
    dual_copy_sync(dual && g_hud_dual_alt); // portal-mod E27
    if (dual)
        calc_dual_transform();
    const bool sw = dual_swapped();
    static int e27_drawn = -1;
    if (dual && int(sw) != e27_drawn)
    {
        e27_drawn = int(sw);
        Msg("portal-mod E27: drawn %s, frame %u", sw ? "swapped" : "as is", Device.dwFrame);
    }
    ::Render->add_Visual(context_id, root, m_model->dcast_RenderVisual(), sw ? m_item_transform_dual : m_item_transform);
    if (dual)
    {
        IKinematics* other = m_dual_model ? m_dual_model : m_model;
        extern bool g_r_dsgraph_dup_ok; // portal-mod E26b: the render graph takes a visual once a pass otherwise
        g_r_dsgraph_dup_ok = true;
        ::Render->add_Visual(context_id, root, other->dcast_RenderVisual(), sw ? m_item_transform : m_item_transform_dual);
        g_r_dsgraph_dup_ok = false;
    }"""),
    # ---- the mirror transform kept up to date for the fire point too
    ("""    m_parent->calc_transform(m_attach_place_idx, m_attach_offset, m_item_transform);
    m_upd_firedeps_frame = Device.dwFrame;
""", "after",
     """    extern bool g_hud_dual; // portal-mod E27 (defined below)
    if (g_hud_dual && m_attach_place_idx == 0)
        calc_dual_transform(); // portal-mod E27
"""),
    # ---- the fire point from the hand that fired
    ("""void attachable_hud_item::setup_firedeps(firedeps& fd)
{
    update(false);
""", "after",
     """    const Fmatrix& m_item_transform = dual_swapped() ? m_item_transform_dual : this->m_item_transform; // portal-mod E27
"""),
    # ---- every shot hands over
    ("""        R_ASSERT3(M2.valid(), "model has no motion [idle] ", m_visual_name.c_str());
""", "after",
     """
        // portal-mod E27: a shot in alternate fire - the gun that fired last goes on in the copy from where it was, this
        // one fires from the other hand
        const bool e27_shot = strstr(anm_name_b.c_str(), "shot") || strstr(anm_name_b.c_str(), "shoot");
        if (e27_shot && m_dual_model && g_hud_dual && g_hud_dual_alt && m_attach_place_idx == 0)
        {
            if (m_dual_last_motion.valid())
                m_dual_idle_at = Device.fTimeGlobal + hud_dual_play(m_dual_model, m_dual_last_motion, m_dual_last_speed, Device.fTimeGlobal - m_dual_last_t);
            g_hud_dual_swap = !g_hud_dual_swap;
            Msg("portal-mod E27: shot [%s] -> %s hand, t %.3f", anm_name_b.c_str(), g_hud_dual_swap ? "left" : "right", Device.fTimeGlobal);
        }
        if (e27_shot)
        {
            m_dual_last_motion = M2;
            m_dual_last_t = Device.fTimeGlobal;
            m_dual_last_speed = speed;
        }
"""),
    # ---- the copy goes with the item
    ("""attachable_hud_item::~attachable_hud_item()
{
""", "after",
     """    dual_copy_sync(false); // portal-mod E27
"""),
])

patch("xrGame/level_script.cpp", [
    ("static bool hud_dual_on() { return g_hud_dual; }", "after",
     """
// portal-mod E27: alternate fire (player_hud.cpp)
extern bool g_hud_dual_alt, g_hud_dual_swap;
static void hud_dual_alt(bool on) { g_hud_dual_alt = on; }
static bool hud_dual_swapped() { return g_hud_dual_swap; }"""),
    ("def(\"hud_dual\", &hud_dual), def(\"hud_dual_on\", &hud_dual_on), // portal-mod E26", "replace",
     "def(\"hud_dual\", &hud_dual), def(\"hud_dual_on\", &hud_dual_on), // portal-mod E26\n"
     "            def(\"hud_dual_alt\", &hud_dual_alt), def(\"hud_dual_swapped\", &hud_dual_swapped), // portal-mod E27"),
])

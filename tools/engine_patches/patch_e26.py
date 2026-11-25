"""portal-mod engine patch E26: dual wield - a gun in each hand, as in the films (the T-800 video, user 2026-11-16).

SoC's weapon HUD models carry both arms (the left one steadies the gun). With level.hud_dual(true) the item in the
main HUD slot is drawn twice: as it is, and mirrored through the camera's vertical middle plane (its transform reflected
across the camera's right axis: the HUD is drawn with the camera at the origin), and on that model the left arm is
folded away (a bone callback scales bip01_l_clavicle, and so everything under it, to nothing). So the right hand holds
the gun on the right and its mirror image - a left hand - holds the same gun on the left; both play the same
animations (draw, fire, reload) at once.
A reflected transform turns the triangles' winding over, so the sorted-item renderer (the HUD's) culls the other face
for an item whose matrix has a negative determinant (the commented-out "HUD meshes were flipped" hook in OGSR).
Lua: level.hud_dual(bool), level.hud_dual_on() -> bool. The gameplay (two pistols needed, double damage and ammo)
is pm_dual.script's.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E26"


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


patch("Layers/xrRender/r__dsgraph_render.cpp", [
    ("""    const float lod = calcLOD(item.first);
    dsgraph.cmd_list.lod.set_lod(lod); // !!!
    V->Render(dsgraph.cmd_list, lod, dsgraph.phase == CRender::PHASE_SMAP);
}""", "replace",
     """    // portal-mod E26: a mirrored HUD item (dual wield) has its winding turned over: cull the other face for it
    const Fmatrix& M = item.second.Matrix;
    Fvector cr;
    cr.crossproduct(M.i, M.j);
    const bool flipped = cr.dotproduct(M.k) < 0.f;
    if (flipped)
        dsgraph.cmd_list.set_CullMode(CULL_CW);

    const float lod = calcLOD(item.first);
    dsgraph.cmd_list.lod.set_lod(lod); // !!!
    V->Render(dsgraph.cmd_list, lod, dsgraph.phase == CRender::PHASE_SMAP);

    if (flipped)
        dsgraph.cmd_list.set_CullMode(CULL_CCW);
}"""),
])

patch("xrGame/player_hud.cpp", [
    ("""void attachable_hud_item::render(u32 context_id, IRenderable* root)
{
    ::Render->add_Visual(context_id, root, m_model->dcast_RenderVisual(), m_item_transform);
""", "replace",
     """// portal-mod E26: dual wield - the main slot's item drawn again mirrored, its left arm folded away
bool g_hud_dual = false;

static void hud_dual_fold(CBoneInstance* B)
{
    const Fvector p = B->mTransform.c;
    B->mTransform.scale(0.0001f, 0.0001f, 0.0001f);
    B->mTransform.c = p;
}

static Fvector hud_dual_reflect(const Fvector& v, const Fvector& n)
{
    Fvector r;
    r.mad(v, n, -2.f * v.dotproduct(n));
    return r;
}

void attachable_hud_item::render(u32 context_id, IRenderable* root)
{
    const bool dual = g_hud_dual && m_attach_place_idx == 0;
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
        ::Render->add_Visual(context_id, root, m_model->dcast_RenderVisual(), m_item_transform_dual);
    }
"""),
])

patch("xrGame/player_hud.h", [
    ("    Fmatrix m_item_transform;", "after",
     "\n    Fmatrix m_item_transform_dual; // portal-mod E26: its mirror image (dual wield)"),
])

patch("xrGame/level_script.cpp", [
    ("static void bot_move2(int fwd, int strafe, bool sprint, bool jump, bool crouch, bool accel)", "before",
     """// portal-mod E26: dual wield (player_hud.cpp)
extern bool g_hud_dual;
static void hud_dual(bool on) { g_hud_dual = on; }
static bool hud_dual_on() { return g_hud_dual; }
"""),
    ("def(\"portal_move_npc\", &portal_move_npc), // portal-mod E24", "replace",
     "def(\"portal_move_npc\", &portal_move_npc), // portal-mod E24\n            def(\"hud_dual\", &hud_dual), def(\"hud_dual_on\", &hud_dual_on), // portal-mod E26"),
])

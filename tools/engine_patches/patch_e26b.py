"""portal-mod engine patch E26b: dual wield, the mirror copy actually drawn (E26 follow-up, 2026-11-16).

E26 added the HUD item a second time with a mirrored transform, and nothing showed: the render graph takes a visual
once per frame and pass (r_dsgraph_insert_dynamic returns when the visual's marker is already this pass's - shared
static meshes reached through two sectors), so the second add of the same model was dropped. A flag lets one add
through: player_hud.cpp raises it around the mirror copy's add_Visual only.
"""
from pathlib import Path

# (the helper as in patch_e26.py, which patches on import)
ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E26b"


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


patch("Layers/xrRender/r__dsgraph_build.cpp", [
    ("""void R_dsgraph_structure::r_dsgraph_insert_dynamic(IRenderable* root, dxRender_Visual* pVisual, Fmatrix& xform, Fvector& center)
{
    if (pVisual->getVisData().marker[context_id] == marker)
        return;""", "replace",
     """// portal-mod E26b: raised by player_hud.cpp around the dual wield mirror copy - the same HUD model once more this pass
bool g_r_dsgraph_dup_ok = false;

void R_dsgraph_structure::r_dsgraph_insert_dynamic(IRenderable* root, dxRender_Visual* pVisual, Fmatrix& xform, Fvector& center)
{
    if (pVisual->getVisData().marker[context_id] == marker && !g_r_dsgraph_dup_ok)
        return;"""),
])

patch("xrGame/player_hud.cpp", [
    ("""        ::Render->add_Visual(context_id, root, m_model->dcast_RenderVisual(), m_item_transform_dual);""", "replace",
     """        extern bool g_r_dsgraph_dup_ok; // portal-mod E26b: the render graph takes a visual once a pass otherwise
        g_r_dsgraph_dup_ok = true;
        ::Render->add_Visual(context_id, root, m_model->dcast_RenderVisual(), m_item_transform_dual);
        g_r_dsgraph_dup_ok = false;"""),
])

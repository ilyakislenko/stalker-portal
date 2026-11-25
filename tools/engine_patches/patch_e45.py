"""portal-mod engine patch E45: the drone's camera - a second view of the world from a free camera into a texture the
HUD shows as picture in picture (user, 2026-11-24: "a drone you can send out and call back and drop at a given spot, so
a mini screen of shared vision shows up on the screen").

OGSR has no second viewport that works (SecondVP is only a render target and an empty AfterWorldRender), but E2 already
renders the world a second time from a virtual camera (CRender::RenderPortalView, the view through a portal). The drone
reuses that pass:

  level.drone_view(pos, dir, top, hide_id, fov)

asks for one picture from pos looking along dir (top = roughly up) on the next frame's render, with the object hide_id
not drawn (the drone itself; 65535 = none) and the vertical field of view fov in degrees (0 = the main camera's).
Lua calls it on the frames it wants a picture (the HUD's rate), so the cost is paced from the script. Level.cpp runs
the pass after E2's portal view and before the main view: the clip plane is put at the projection's own near distance
along the view, so E2's oblique near plane comes out as the standard projection; the player's model is shown (as E18
does through a portal) unless hide_id is the actor. In phase_combine the drone's pass (portal_mod_drone_pass) does not
stop at the portal's HDR copy: it goes on through bloom and tonemap, then its own blur, SSFX bloom and combine_2 (the
final grade, without motion blur and with lens flares off for that draw: the main view's flares would show in it), and
is copied into rt_drone0 ("$user$drone0", R16G16B16A16F like rt_Generic_0). AA / sunshafts / motion blur are left out
(they keep history from the main view). Its bloom smoothing factor is put back after it; the luminance it writes is
overwritten by the main view before use. (Take drone_02: without the SSFX bloom and combine_2 the picture came out
much darker than the main view.)
The portals the drone sees are drawn closed (the swirl): rt_portal0 holds the player's view through them.
CUIStatic:InitTextureEx(texture, shader) is exported to Lua: the HUD draws "$user$drone0" with "hud\\set" (no blending).
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E45"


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


patch("xr_3da/Render.cpp", [
    ("""ENGINE_API bool portal_mod_view_prev{}; // portal-mod E19
""", "after", """ENGINE_API bool portal_mod_drone_pass{}; // portal-mod E45
ENGINE_API float portal_mod_pass_zoom{1.f}; // portal-mod E45
"""),
])

patch("Layers/xrRenderPC_R4/r2_types.h", [
    ("""#define r2_RT_portal0 "$user$portal0" // portal-mod E2
""", "after", """#define r2_RT_drone0 "$user$drone0" // portal-mod E45
"""),
])

patch("Layers/xrRenderPC_R4/r4_rendertarget.h", [
    ("""    ref_rt rt_portal0; // portal-mod E2: HDR view through a portal
""", "after", """    ref_rt rt_drone0; // portal-mod E45: the drone's camera, tonemapped (the HUD's picture in picture)
"""),
])

patch("Layers/xrRenderPC_R4/r4_rendertarget.cpp", [
    ("""        rt_portal0.create(r2_RT_portal0, w, h, DXGI_FORMAT_R16G16B16A16_FLOAT); // portal-mod E2
""", "after", """        rt_drone0.create(r2_RT_drone0, w, h, DXGI_FORMAT_R16G16B16A16_FLOAT); // portal-mod E45: as rt_Generic_0 (CopyResource)
"""),
])

patch("Layers/xrRenderPC_R4/r4_rendertarget_phase_combine.cpp", [
    ("""#include "../xrRender/dxEnvironmentRender.h"
""", "after", """
// portal-mod E45: defined in xr_3da/Render.cpp (declared here, not in Render.h, so the patch rebuilds only what uses them)
ENGINE_API extern bool portal_mod_drone_pass; // the second pass is the drone's camera (tonemapped into rt_drone0)
ENGINE_API extern float portal_mod_pass_zoom; // the second pass's projection scale (1 = the main camera's field of view)
"""),
    ("""    if (portal_mod_pass)
    {
        HW.get_context(cmd_list.context_id)->CopyResource(rt_portal0->pSurface, rt_Generic_0->pSurface);
        return;
    }
""", "replace", """    if (portal_mod_pass && !portal_mod_drone_pass) // portal-mod E45: the drone's view goes on to bloom and tonemap
    {
        HW.get_context(cmd_list.context_id)->CopyResource(rt_portal0->pSurface, rt_Generic_0->pSurface);
        return;
    }
"""),
    ("""    if (g_hud && g_hud->RenderActiveItemUIQuery())
        dsgraph.r_dsgraph_render_hud_ui();
""", "replace", """    if (!portal_mod_pass && g_hud && g_hud->RenderActiveItemUIQuery()) // portal-mod E45: not in the drone's view
        dsgraph.r_dsgraph_render_hud_ui();
"""),
    ("""        cmd_list.set_Stencil(FALSE);
        phase_bloom(cmd_list); // HDR RT invalidated here
""", "replace", """        cmd_list.set_Stencil(FALSE);
        const float bloom_factor = f_bloom_factor; // portal-mod E45: the drone's pass leaves the main view's smoothing alone
        phase_bloom(cmd_list); // HDR RT invalidated here
        if (portal_mod_pass)
            f_bloom_factor = bloom_factor;
"""),
    ("""        RenderScreenTriangle(cmd_list, rt_Generic_combine, s_combine->E[2]);
        HW.get_context(cmd_list.context_id)->CopyResource(rt_Generic_0->pSurface, rt_Generic_combine->pSurface);
    }
""", "after", """
    // portal-mod E45: the drone's camera ends here - its own blur and SSFX bloom and the final grade (combine_2 without
    // motion blur or lens flares: the main view's flares would show in it), copied into rt_drone0. AA, sunshafts and
    // motion blur keep the main view's history and are left out.
    if (portal_mod_pass)
    {
        phase_blur(cmd_list);
        if (ps_r2_ls_flags.test(R2FLAG_SSFX_BLOOM))
            phase_ssfx_bloom(cmd_list);
        const BOOL flares = ps_r2_ls_flags_ext.test(R2FLAGEXT_LENS_FLARE);
        ps_r2_ls_flags_ext.set(R2FLAGEXT_LENS_FLARE, FALSE);
        RenderScreenTriangle(cmd_list, rt_Generic_combine, s_combine->E[3], [&]() {
            cmd_list.set_c("m_current", Device.mProject);
            cmd_list.set_c("m_previous", Device.mProject);
            cmd_list.set_c("m_blur", 0.f, 0.f, 0.f, 0.f);
        });
        ps_r2_ls_flags_ext.set(R2FLAGEXT_LENS_FLARE, flares);
        HW.get_context(cmd_list.context_id)->CopyResource(rt_drone0->pSurface, rt_Generic_combine->pSurface);
        return;
    }
"""),
])

patch("Layers/xrRenderPC_R4/r4_R_render.cpp", [
    ("""#include "../xrRender/QueryHelper.h"
""", "after", """
// portal-mod E45: defined in xr_3da/Render.cpp (declared here, not in Render.h, so the patch rebuilds only what uses them)
ENGINE_API extern bool portal_mod_drone_pass; // the second pass is the drone's camera (tonemapped into rt_drone0)
ENGINE_API extern float portal_mod_pass_zoom; // the second pass's projection scale (1 = the main camera's field of view)
"""),
    ("""            const float see = portal_mod_pass ? (portal_mod_view_prev ? 1.f : 0.f) : portal.params.w;
""", "replace", """            // portal-mod E45: the drone's camera sees them closed (rt_portal0 is the player's view through them)
            const float see = portal_mod_pass ? (portal_mod_view_prev && !portal_mod_drone_pass ? 1.f : 0.f) : portal.params.w;
"""),
    ("""    portal_mod_P_std.set(s_proj);
""", "replace", """    portal_mod_P_std.set(s_proj);
    portal_mod_P_std._11 *= portal_mod_pass_zoom; // portal-mod E45: the drone camera's own field of view
    portal_mod_P_std._22 *= portal_mod_pass_zoom;
"""),
    ("""    portal_mod_P_obl.set(s_proj);
""", "replace", """    portal_mod_P_obl.set(portal_mod_P_std); // portal-mod E45
"""),
])

patch("xrGame/Level.cpp", [
    ("""void CLevel::OnRender()
{
    inherited::OnRender();

    portal_mod_render_view(); // portal-mod E2
""", "replace", """// portal-mod E45: defined in xr_3da/Render.cpp (declared here, not in Render.h, so the patch rebuilds only what uses them)
ENGINE_API extern bool portal_mod_drone_pass; // the second pass is the drone's camera (tonemapped into rt_drone0)
ENGINE_API extern float portal_mod_pass_zoom; // the second pass's projection scale (1 = the main camera's field of view)

// portal-mod E45: the drone's camera - one more pass from a free camera into rt_drone0 (tonemapped) on the frames Lua asks
// for one (level.drone_view); the HUD's picture in picture shows "$user$drone0"
static struct
{
    bool want{};
    Fvector pos{}, dir{}, top{};
    u16 hide{u16(-1)};
    float fov{};
} portal_mod_drone;

void portal_mod_drone_request(const Fvector& pos, const Fvector& dir, const Fvector& top, u16 hide, float fov)
{
    portal_mod_drone.want = true;
    portal_mod_drone.pos = pos;
    portal_mod_drone.dir = dir;
    portal_mod_drone.top = top;
    portal_mod_drone.hide = hide;
    portal_mod_drone.fov = fov;
}

static void portal_mod_render_drone()
{
    if (!portal_mod_drone.want)
        return;
    portal_mod_drone.want = false;

    Fvector dir = portal_mod_drone.dir, top = portal_mod_drone.top, right;
    if (dir.square_magnitude() < EPS)
        return;
    dir.normalize();
    right.crossproduct(top, dir);
    if (right.square_magnitude() < EPS)
        right.crossproduct(Fvector().set(0.f, 0.f, 1.f), dir);
    if (right.square_magnitude() < EPS)
        return;
    right.normalize();
    top.crossproduct(dir, right);

    // the clip plane at the projection's own near distance along the view: E2's oblique near plane = the standard one
    const Fmatrix& P = Device.mProject;
    const float near_d = _abs(P._33) > EPS ? -P._43 / P._33 : 0.2f;
    Fvector on_plane;
    on_plane.mad(portal_mod_drone.pos, dir, near_d);
    Fplane clip;
    clip.build(on_plane, dir);

    CObject* hide = portal_mod_drone.hide != u16(-1) ? Level().Objects.net_Find(portal_mod_drone.hide) : nullptr;
    CActor* me = smart_cast<CActor*>(Level().CurrentViewEntity());
    const bool show_me = me && me != hide && !me->getVisible() && me->g_Alive() && !me->Holder(); // as E18 through a portal
    const bool hid = hide && hide->getVisible();
    if (show_me)
        me->setVisible(TRUE);
    if (hid)
        hide->setVisible(FALSE);

    portal_mod_pass_zoom = 1.f;
    if (portal_mod_drone.fov > 1.f && portal_mod_drone.fov < 170.f && Device.fFOV > 1.f)
        portal_mod_pass_zoom = std::tan(deg2rad(Device.fFOV) * 0.5f) / std::tan(deg2rad(portal_mod_drone.fov) * 0.5f);
    portal_mod_drone_pass = true;
    Render->RenderPortalView(portal_mod_drone.pos, dir, top, clip);
    portal_mod_drone_pass = false;
    portal_mod_pass_zoom = 1.f;

    if (hid)
        hide->setVisible(TRUE);
    if (show_me)
        me->setVisible(FALSE);
}

void CLevel::OnRender()
{
    inherited::OnRender();

    portal_mod_render_view(); // portal-mod E2
    portal_mod_render_drone(); // portal-mod E45
"""),
])

patch("xrGame/level_script.cpp", [
    ("""// portal-mod E41: a physics object (a scene's prop) held at pos""", "before", """// portal-mod E45: one picture from the drone's camera on the next render (Level.cpp -> "$user$drone0"); hide = an object
// not drawn in it (65535: none), fov = vertical degrees (0: the main camera's)
extern void portal_mod_drone_request(const Fvector& pos, const Fvector& dir, const Fvector& top, u16 hide, float fov);
static void drone_view(Fvector pos, Fvector dir, Fvector top, int hide, float fov)
{
    portal_mod_drone_request(pos, dir, top, hide < 0 || hide > 65535 ? u16(-1) : u16(hide), fov);
}

"""),
    ("""            def("portal_pose_object", &portal_pose_object), // portal-mod E41
""", "after", """            def("drone_view", &drone_view), // portal-mod E45
"""),
])

# the picture in picture is drawn with "hud\\set" (no blending: the tonemapped target's alpha is not 1)
patch("xrGame/ui/UIStatic_script.cpp", [
    ("""                  .def("InitTexture", &CUIStatic::InitTexture)
""", "after", """                  .def("InitTextureEx", &CUIStatic::InitTextureEx) // portal-mod E45: a texture with its own shader
"""),
])

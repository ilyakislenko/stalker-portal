r"""portal-mod engine patch E56: dents in any wall (the user, 2026-11-25: shooting in the bar left nothing to see - no thin
walls there, an assault rifle's chips tiny; destruction to show on any wall and surface).
  - xrGame/portal_mod_destruct.cpp (from tools/engine_patches/e54/, copied as E54 does): a round on any face of stone,
    concrete, brick, asphalt, tile or wood adds up at the spot; past [pm_destruct] dent_need it is a dent that grows with
    the hits (one round of a heavy calibre, a few of an assault rifle's); a blast dents the faces round it on any level
    and throws chunks; chips bigger and more of them; the dents kept with the game (after the holes in a level's blob);
    level.destruct_dent_at(pos). My Mods' "destruct" switch (E55) stops them too. The render graph takes a visual once
    a pass (r__dsgraph_build.cpp's marker) and the bowls and chips share their models: g_r_dsgraph_dup_ok round their
    add_Visual (before it a second dent of a variant showed the sky through its cut, one chip of a model was drawn).
  - Layers/xrRender/Blender_Recorder_StandartBinding.cpp: portal_mod_dents (world space, the nearest first, filled by the
    game each frame) to the shaders as pm_dents_a/b/c in view space, in groups of 8 slots of spatially close dents with a
    sphere round each group (pm_dents_g): a pixel outside a group's sphere skips its dents (35 dents in sight cost 4.5 ms
    a frame looped one by one over every pixel of the level).
  - Layers/xrRenderPC_R4/r4.cpp: pack_gbuffer cuts the level's faces away inside a dent's ragged edge and darkens a band
    round it (pm_dent_clip, after E54b's pm_hole_clip); the game draws a bowl behind the cut (meshes\portal_mod\destruct\
    dents, tools/destruct_build.py write_dents). Not in the grass, particles, far LODs or the HUD (PM_NO_DENTS by the
    shader's name in shader_compile).
  - Layers/xrRenderPC_R4/r4_loader.cpp: portal_mod_ctx_smap - a render context drawing a shadow map (the bowls cast none).
  - Layers/xrRender/LightTrack.cpp: a renderable with pROS_Allowed 3 (a dent's bowl) traces its light from its model's
    centre (out in front of the wall), not 0.3 of its model's radius above it (0.6 m: under a ledge, black).
  - xrGame/level_script.cpp, portal_mod_destruct.h: level.destruct_dent_at.
"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("patch_e54", HERE / "patch_e54.py")
e54 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(e54)
ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E56"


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


BINDERS = r'''

// portal-mod E56: dents in any face (xrGame/portal_mod_destruct.cpp fills them every frame in world space, the nearest
// first: centre & radius, normal & the edge's seed, tangent & the dark band's width; portal_mod_dents_count of them). The
// shaders get them in view space as pm_dents_a/b/c, the one after the last zero - the end (r4.cpp injects the clip).
Fvector4 portal_mod_dents[3][48]{};
u32 portal_mod_dents_count{};
template <int K>
class cl_pm_dents final : public R_constant_setup
{
    void setup(CBackend& cmd_list, R_constant* C) override
    {
        const u32 n = _min(portal_mod_dents_count, 48u);
        for (u32 i = 0; i < n; ++i)
        {
            const Fvector4& v = portal_mod_dents[K][i];
            Fvector o;
            if constexpr (K == 0)
                cmd_list.xforms.m_v.transform_tiny(o, Fvector{v.x, v.y, v.z});
            else
                cmd_list.xforms.m_v.transform_dir(o, Fvector{v.x, v.y, v.z});
            cmd_list.set_ca(C, i, o.x, o.y, o.z, v.w);
        }
        if (n < 48)
            cmd_list.set_ca(C, n, 0.f, 0.f, 0.f, 0.f);
    }
};
static cl_pm_dents<0> binder_pm_dents_a;
static cl_pm_dents<1> binder_pm_dents_b;
static cl_pm_dents<2> binder_pm_dents_c;
// the groups of 8 slots (spatially close dents) and a sphere round each: a pixel outside it skips the group's dents
Fvector4 portal_mod_dents_groups[6]{};
u32 portal_mod_dents_groups_count{};
class cl_pm_dents_g final : public R_constant_setup
{
    void setup(CBackend& cmd_list, R_constant* C) override
    {
        const u32 n = _min(portal_mod_dents_groups_count, 6u);
        for (u32 i = 0; i < n; ++i)
        {
            const Fvector4& v = portal_mod_dents_groups[i];
            Fvector o;
            cmd_list.xforms.m_v.transform_tiny(o, Fvector{v.x, v.y, v.z});
            cmd_list.set_ca(C, i, o.x, o.y, o.z, v.w);
        }
        if (n < 6)
            cmd_list.set_ca(C, n, 0.f, 0.f, 0.f, 0.f);
    }
};
static cl_pm_dents_g binder_pm_dents_g;'''

DENTS_HLSL = r'''static const char* PM_DENTS_HLSL =
    "// portal-mod E56: dents in any face (xrGame/portal_mod_destruct.cpp): view space, the nearest first, radius 0 - the end.\n"
    "// a: the centre on the face, radius; b: the face's normal, the edge's seed; c: a tangent, the band round it (x radius:\n"
    "// > 0 a round's dust, lighter; < 0 a blast's soot). The level's face is cut away inside the ragged edge (the game draws a\n"
    "// bowl behind it), a thin dark lip at the edge.\n"
    "uniform float4 pm_dents_a[48];\n"
    "uniform float4 pm_dents_b[48];\n"
    "uniform float4 pm_dents_c[48];\n"
    "// slot g*8.. g*8+7: group g of spatially close dents (a zero radius ends the group); pm_dents_g: a sphere round each\n"
    "// group (view space; a zero radius - no more groups)\n"
    "uniform float4 pm_dents_g[6];\n"
    "void pm_dent_clip(float3 pmP, float3 pmN, inout float4 col)\n"
    "{\n"
    "    float3 ax = float3(m_W._11, m_W._21, m_W._31);\n"
    "    float s2 = dot(ax, ax);\n"
    "    bool level_geom = (abs(m_W._14) + abs(m_W._24) + abs(m_W._34)) == 0.0 || abs(s2 - 1.0002) < 0.00004;\n"
    "    if (!level_geom)\n"
    "    {\n"
    "        // a dent's bowl (its j axis 1.0008 x its i): fresh broken stone, lighter at the top, darker the deeper as the\n"
    "        // light hardly gets in (the model's z: 0 at the face, -0.45 at the bottom)\n"
    "        float3 aj = float3(m_W._12, m_W._22, m_W._32);\n"
    "        if (abs(dot(aj, aj) / max(s2, 1e-10) - 1.0016) < 0.0003)\n"
    "        {\n"
    "            float3 K = float3(m_WV._13, m_WV._23, m_WV._33);\n"
    "            float3 O = float3(m_WV._14, m_WV._24, m_WV._34);\n"
    "            float ao = saturate(1.0 + dot(pmP - O, K) / max(dot(K, K), 1e-10) / 0.45);\n"
    "            col.rgb *= lerp(0.45, 1.1, ao);\n"
    "        }\n"
    "        return;\n"
    "    }\n"
    "    float shade = 1.0;\n"
    "    [loop] for (int g = 0; g < 6; ++g)\n"
    "    {\n"
    "        float4 G = pm_dents_g[g];\n"
    "        if (G.w <= 0.0)\n"
    "            break;\n"
    "        float3 dg = pmP - G.xyz;\n"
    "        if (dot(dg, dg) > G.w * G.w)\n"
    "            continue;\n"
    "        [loop] for (int j = 0; j < 8; ++j)\n"
    "        {\n"
    "            int i = g * 8 + j;\n"
    "            float4 a = pm_dents_a[i];\n"
    "            if (a.w <= 0.0)\n"
    "                break;\n"
    "            float4 c = pm_dents_c[i];\n"
    "            float3 d = pmP - a.xyz;\n"
    "            float dd = dot(d, d);\n"
    "            float reach = a.w * (1.32 + abs(c.w)) + 0.01;\n"
    "            if (dd > reach * reach)\n"
    "                continue;\n"
    "            float4 b = pm_dents_b[i];\n"
    "            float h = dot(d, b.xyz);\n"
    "            if (abs(h) > 0.03 + 0.25 * a.w || dot(pmN, b.xyz) < 0.35)\n"
    "                continue;\n"
    "            float3 bt = cross(b.xyz, c.xyz);\n"
    "            float th = atan2(dot(d, bt), dot(d, c.xyz));\n"
    "            float s = b.w;\n"
    "            float edge = a.w * (1.0 + 0.09 * sin(3.0 * th + s) + 0.08 * sin(7.0 * th + 2.3 * s) + 0.06 * sin(13.0 * th + 3.7 * s)\n"
    "                                + 0.04 * sin(23.0 * th + 5.1 * s));\n"
    "            float rr = sqrt(max(dd - h * h, 0.0));\n"
    "            clip(rr - edge);\n"
    "            // a thin dark lip at the edge; round it a round's fresh dust (c.w > 0, lighter) or a blast's soot (c.w < 0)\n"
    "            float t = saturate((rr - edge) / (abs(c.w) * a.w + 0.004));\n"
    "            float lip = saturate((rr - edge) / (0.1 * a.w + 0.003));\n"
    "            shade *= (c.w > 0.0 ? lerp(1.28, 1.0, t) : lerp(0.3, 1.0, t * t)) * lerp(0.4, 1.0, lip);\n"
    "        }\n"
    "    }\n"
    "    col.rgb = saturate(col.rgb * shade);\n"
    "}\n\n";

'''

SMAP = r'''// portal-mod E56: a render context drawing a shadow map, any light's (xrGame/portal_mod_destruct.cpp: a dent's bowl casts none)
bool portal_mod_ctx_smap(u32 context_id) { return RImplementation.get_context(context_id).phase == CRender::PHASE_SMAP; }
'''


def main():
    e54.copy_module()
    patch("Layers/xrRender/Blender_Recorder_StandartBinding.cpp", [
        ("} binder_pm_holes;", "after", BINDERS),
        ('    r_Constant("pm_holes", &binder_pm_holes); // portal-mod E54b\n', "after",
         '    r_Constant("pm_dents_a", &binder_pm_dents_a); // portal-mod E56\n'
         '    r_Constant("pm_dents_b", &binder_pm_dents_b);\n'
         '    r_Constant("pm_dents_c", &binder_pm_dents_c);\n'
         '    r_Constant("pm_dents_g", &binder_pm_dents_g);\n'),
    ])
    patch("Layers/xrRenderPC_R4/r4.cpp", [
        ("// pack_gbuffer gets the clip at its start, the helper before it\n", "before", DENTS_HLSL),
        (r'''    s.insert(brace + 1, "\n    pm_hole_clip(pos.xyz, col);\n");
    s.insert(at, PM_HOLES_HLSL);''', "replace",
         r'''    s.insert(brace + 1, "\n    pm_hole_clip(pos.xyz, col);\n#ifndef PM_NO_DENTS\n    pm_dent_clip(pos.xyz, norm.xyz, col); // portal-mod E56\n#endif\n");
    s.insert(at, PM_DENTS_HLSL); // portal-mod E56: after the holes' helper (m_W)
    s.insert(at, PM_HOLES_HLSL);'''),
        ('    if (CApplication::CheckCsCopMode())\n        defines.emplace_back("USE_CS_COP_LMAP", "1");\n', "after",
         '\n    // portal-mod E56: no dents in the grass, particles, far LODs or the HUD (the most pixels, none of them a wall\'s)\n'
         '    if (strstr(name, "grass") || strstr(name, "particle") || strstr(name, "hud") || !xr_strcmp(name, "lod"))\n'
         '        defines.emplace_back("PM_NO_DENTS", "1");\n'),
    ])
    patch("Layers/xrRenderPC_R4/r4_loader.cpp", [
        ("void portal_mod_render_queue_ib(bool fast, u32 ib, const u16* data, u32 count)", "before", SMAP),
    ])
    patch("Layers/xrRender/LightTrack.cpp", [
        ("    position.y += .3f * vis.sphere.R;\n", "replace",
         "    if (O->renderable.pROS_Allowed != 3) // portal-mod E56: a dent's bowl - traced from its own point, out in front of the wall\n"
         "        position.y += .3f * vis.sphere.R;\n"),
    ])
    patch("xrGame/level_script.cpp", [
        ('            def("destruct_hole_at", &portal_mod_destruct::lua_hole_at), // portal-mod E54b\n', "after",
         '            def("destruct_dent_at", &portal_mod_destruct::lua_dent_at), // portal-mod E56: the radius of a dent there\n'),
    ])


if __name__ == "__main__":
    main()

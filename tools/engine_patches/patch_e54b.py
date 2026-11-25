"""portal-mod engine patch E54b: holes shot through thin walls anywhere on a level (user, 2026-11-25: "holes in walls
that are not too thick"). On top of E54 (patch_e54.py, e54/portal_mod_destruct.cpp, which holds the holes' logic).

A heavy round on stone, concrete, brick or wood measures the wall behind the hit (a ray on from inside it to the far
face, up to [pm_destruct] hole_max_thick); rounds into the same spot add up, and once their damage passes what the
wall's thickness and material take, a hole opens - a sphere across the wall, wider with every round after. Then:

  pack_gbuffer (shaders)  the level's geometry inside the 32 holes nearest the camera is not drawn (clip), its edge
                          darkened. Injected into common_functions.h as the renderer compiles it (CRender's shader
                          includer) - the game's shader files stay as they are. Only geometry drawn with the identity
                          world matrix (the level itself) and a building's standing pieces (E54: drawn scaled 1.0001)
  firetrace_callback      a bullet at the level inside an open hole flies on
  CHOM::Allowed           with a hole near the camera the occluders are off (they would hide what is seen through it)
  pm_holes binder         the holes in view space for the shaders (Blender_Recorder_StandartBinding.cpp)
  portal_mod_ps_exists    whether a particle effect or group is in particles.xr (the config's names are checked)

Lua: level.destruct_hole_at(pos) - the radius of the open hole around pos (0: none); level.destruct_wall_probe(from, dir,
range) - what a bullet meets: a vector (its distance, the wall's thickness as a hole measures it, its chip class).
"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("patch_e54", HERE / "patch_e54.py")
e54 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(e54)
MARK = "portal-mod E54b"


def patch(rel, edits):
    e54.patch(rel, edits, mark=MARK)


BINDER = """
// portal-mod E54b: holes shot through thin walls (xrGame/portal_mod_destruct.cpp fills them every frame in world space:
// centre, radius; radius 0 - none). The shaders get them in view space as pm_holes (r4.cpp injects the clip).
Fvector4 portal_mod_holes[32]{};
bool portal_mod_holes_near{};
static class cl_pm_holes final : public R_constant_setup
{
    void setup(CBackend& cmd_list, R_constant* C) override
    {
        for (u32 i = 0; i < 32; ++i)
        {
            const Fvector4& h = portal_mod_holes[i];
            Fvector v{};
            if (h.w > 0.f)
                cmd_list.xforms.m_v.transform_tiny(v, Fvector{h.x, h.y, h.z});
            cmd_list.set_ca(C, i, v.x, v.y, v.z, h.w);
        }
    }
} binder_pm_holes;
"""

HLSL = r'''static const char* PM_HOLES_HLSL =
    "// portal-mod E54b: holes shot through thin walls (xrGame/portal_mod_destruct.cpp): view-space spheres, radius 0 - none.\n"
    "// Only the level's own geometry (the identity world matrix) and a building's standing pieces (drawn scaled 1.0001).\n"
    "uniform float4 pm_holes[32];\n"
    "void pm_hole_clip(float3 P, inout float4 col)\n"
    "{\n"
    "    float3 ax = float3(m_W._11, m_W._21, m_W._31);\n"
    "    float s2 = dot(ax, ax);\n"
    "    bool level_geom = (abs(m_W._14) + abs(m_W._24) + abs(m_W._34)) == 0.0 || abs(s2 - 1.0002) < 0.00004;\n"
    "    if (!level_geom)\n"
    "        return;\n"
    "    float rim = 1.0;\n"
    "    [unroll] for (int i = 0; i < 32; ++i)\n"
    "    {\n"
    "        float4 h = pm_holes[i];\n"
    "        if (h.w > 0.0)\n"
    "        {\n"
    "            float d = distance(P, h.xyz);\n"
    "            clip(d - h.w);\n"
    "            rim = min(rim, saturate((d - h.w) / (0.35 * h.w + 0.02)));\n"
    "        }\n"
    "    }\n"
    "    col.rgb *= lerp(0.25, 1.0, rim * rim);\n"
    "}\n\n";

// pack_gbuffer gets the clip at its start, the helper before it
static void portal_mod_holes_shader(xr_string& s)
{
    const char* sig = "f_deffer pack_gbuffer(float4 norm, float4 pos, float4 col)";
    const size_t at = s.find(sig);
    const size_t brace = at == xr_string::npos ? at : s.find('{', at);
    if (brace == xr_string::npos)
    {
        Msg("! [portal-mod E54b] common_functions.h has no pack_gbuffer(norm, pos, col): wall holes are not drawn");
        return;
    }
    s.insert(brace + 1, "\n    pm_hole_clip(pos.xyz, col);\n");
    s.insert(at, PM_HOLES_HLSL);
}

'''


def main():
    e54.copy_module()
    patch(r"Layers\xrRender\Blender_Recorder_StandartBinding.cpp", [
        ('#include "dxRenderDeviceRender.h"\n', "after", BINDER),
        ('    r_Constant("dev_mProject", &binder_mProject);\n', "after",
         '    r_Constant("pm_holes", &binder_pm_holes); // portal-mod E54b\n'),
    ])
    patch(r"Layers\xrRender\HOM.h", [
        ("class occTri;\n", "after",
         "\n// portal-mod E54b: a hole shot through a wall near the camera (the occluders would hide what is seen through it)\n"
         "extern bool portal_mod_holes_near;\n"),
        ("return !portal_mod_pass && ", "replace", "return !portal_mod_pass && !portal_mod_holes_near && "),
    ])
    patch(r"Layers\xrRenderPC_R4\r4.cpp", [
        ("class includer final : public ID3DInclude\n{\n    IReader* R{};\n", "replace",
         HLSL + "class includer final : public ID3DInclude\n{\n    IReader* R{};\n    xr_string pm_src; // portal-mod E54b\n"),
        ("        R->skip_bom(pFileName);\n", "after",
         "\n"
         "        // portal-mod E54b: holes shot through walls - pack_gbuffer clips the level's geometry inside them\n"
         "        if (strstr(pFileName, \"common_functions.h\"))\n"
         "        {\n"
         "            pm_src.assign(static_cast<const char*>(R->pointer()), R->elapsed());\n"
         "            FS.r_close(R);\n"
         "            portal_mod_holes_shader(pm_src);\n"
         "            *ppData = pm_src.data();\n"
         "            *pBytes = (UINT)pm_src.size();\n"
         "            return D3D_OK;\n"
         "        }\n"),
    ])
    patch(r"Layers\xrRenderPC_R4\r4_loader.cpp", [
        ("", "eof",
         "\n// portal-mod E54b: whether a particle effect or group is in particles.xr (xrGame checks its config's names)\n"
         "bool portal_mod_ps_exists(LPCSTR name) { return name && *name && (RImplementation.PSLibrary.FindPED(name) || RImplementation.PSLibrary.FindPGD(name)); }\n"),
    ])
    patch(r"xrGame\Level_Bullet_Manager_firetrace.cpp", [
        ("        SGameMtl* mtl = GMLib.GetMaterialByIdx(hit_material_idx);\n        if (fsimilar(mtl->fShootFactor, 1.0f, EPS))", "replace",
         "        SGameMtl* mtl = GMLib.GetMaterialByIdx(hit_material_idx);\n"
         "        if (portal_mod_destruct::hole_pass(end_point)) // portal-mod E54b: through a hole shot in the wall\n"
         "            pData->bStopTracing = false;\n"
         "        else if (fsimilar(mtl->fShootFactor, 1.0f, EPS))"),
    ])
    patch(r"xrGame\level_script.cpp", [
        ('            def("destruct_chips", &portal_mod_destruct::lua_chips),\n', "after",
         '            def("destruct_hole_at", &portal_mod_destruct::lua_hole_at), // portal-mod E54b\n'
         '            def("destruct_wall_probe", &portal_mod_destruct::lua_wall_probe), // portal-mod E54b\n'),
    ])


if __name__ == "__main__":
    main()

r"""portal-mod engine patch E59: poles, fences, lamps and wires break (the user, 2026-11-25: "realistic destructibility
of every object in the world" - the second track's other half after the trees: "Yes, do poles").
  - xrGame/portal_mod_statics.cpp, .h (from tools/engine_patches/e59/): the level's poles (wooden, concrete, metal),
    fence pieces (planks, concrete slabs, mesh), lamps and wires, listed by tools/statics_build.py in
    levels\<level>\level.pms, take damage from rounds on their collision and from blasts ([pm_statics]); past their hit
    points their triangles leave the level's index buffers (written degenerate) and its collision, and they go on as
    rigid bodies of their own models: a pole's top turns over its stump (which stays, with a static box) away from the
    shots or the blast, carrying its lamps, snapping its wires; a fence piece is thrown over; a lamp drops in a burst
    of glass. A falling body hits whoever it reaches by its weight and speed. Kept across level changes and with the
    saved game (<save>.sav.statics). level.statics_info / statics_near / statics_break / statics_debug / statics_probe.
    v2 data (the user: "the collision stays where it flew off from - the air is as hard as a wall"): the level's
    collision triangles the tool cut between objects (a fence's long quad over several pieces) go at load and their
    pieces come in after the level's (append_cform), so a broken piece takes exactly what was under it. A standing plank
    fence piece gives E54b its thickness (thin_at): rounds open holes in it; a broken one's holes and dents go
    (portal_mod_destruct::forget_marks).
  - xrGame/portal_mod_destruct.cpp (tools/engine_patches/e54/, copied as E54 does): the statics ride on its hooks (the
    level's collision read, its index buffers read, a round on a static triangle, a blast, the update, the level's end,
    save and load).
  - Layers/xrRenderPC_R4/r4_loader.cpp: a range of a level index buffer queued (portal_mod_render_queue_ib_part);
    r4_R_render.cpp writes the queue at the next frame's render (UpdateSubresource with a box), after E54's whole
    buffers.
  - xrGame/level_script.cpp: the Lua functions. xrGame/xrGame.vcxproj: the new file.
"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("patch_e58", HERE / "patch_e58.py")
e58 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(e58)
e57 = e58.e57
ENG = e57.ENG
MARK = "portal-mod E59"
SRC = HERE / "e59"


def patch(rel, edits, mark=MARK):
    e57.patch(rel, edits, mark)


def copy_statics():
    for name in ("portal_mod_statics.h", "portal_mod_statics.cpp"):
        text = (SRC / name).read_text(encoding="utf-8")
        for ln, line in enumerate(text.splitlines(), 1):
            if any(ord(c) > 127 for c in line):
                raise SystemExit(f"{name}:{ln}: non-ASCII")
        new = text.replace("\r\n", "\n").replace("\n", "\r\n").encode("ascii")
        dst = ENG / "xrGame" / name
        if not dst.exists() or dst.read_bytes() != new:
            dst.write_bytes(new)
            print("copied", dst.relative_to(ENG))
        else:
            print("same", dst.relative_to(ENG))


LOADER_PART = r"""
// portal-mod E59: a range of a level index buffer (a broken pole's, fence piece's, lamp's triangles written degenerate,
// or put back), written at the next frame's render after E54's whole buffers (r4_R_render.cpp)
struct PortalModIbPart
{
    bool fast;
    u32 ib;
    u32 off; // in indices
    xr_vector<u16> data;
};
xr_vector<PortalModIbPart> portal_mod_ib_parts;
void portal_mod_render_queue_ib_part(bool fast, u32 ib, u32 off, const u16* data, u32 count)
{
    if (data && count)
        portal_mod_ib_parts.push_back(PortalModIbPart{fast, ib, off, xr_vector<u16>(data, data + count)});
}
"""

RENDER_PART_DECL = r"""struct PortalModIbPart // portal-mod E59 (r4_loader.cpp)
{
    bool fast;
    u32 ib;
    u32 off;
    xr_vector<u16> data;
};
extern xr_vector<PortalModIbPart> portal_mod_ib_parts;
"""

RENDER_PART_APPLY = r"""
    if (!portal_mod_ib_parts.empty()) // portal-mod E59: a broken pole's, fence piece's, lamp's triangles out (or back)
    {
        for (const auto& j : portal_mod_ib_parts)
        {
            auto& v = j.fast ? xIB : nIB;
            if (j.ib >= v.size() || !v[j.ib] || j.data.empty())
                continue;
            D3D11_BUFFER_DESC d{};
            v[j.ib]->GetDesc(&d);
            const u32 b0 = j.off * 2, b1 = (j.off + (u32)j.data.size()) * 2;
            if (b1 > d.ByteWidth)
                continue;
            const D3D11_BOX box{b0, 0, 0, b1, 1, 1};
            HW.get_context(CHW::IMM_CTX_ID)->UpdateSubresource(v[j.ib], 0, &box, j.data.data(), 0, 0);
        }
        portal_mod_ib_parts.clear();
    }
"""


def main():
    e57.e54.copy_module()  # portal_mod_destruct.cpp/.h: the statics ride on its hooks (marked E59 there)
    e57.copy_props()
    e58.copy_trees()
    copy_statics()
    patch(r"Layers\xrRenderPC_R4\r4_loader.cpp", [
        ("void portal_mod_render_queue_ib(bool fast, u32 ib, const u16* data, u32 count) { portal_mod_ib_jobs.push_back(PortalModIbJob{fast, ib, xr_vector<u16>(data, data + count)}); }\n",
         "after", LOADER_PART),
    ])
    patch(r"Layers\xrRenderPC_R4\r4_R_render.cpp", [
        ("extern xr_vector<PortalModIbJob> portal_mod_ib_jobs;\n", "after", RENDER_PART_DECL),
        ("        portal_mod_ib_jobs.clear();\n    }\n", "after", RENDER_PART_APPLY),
    ])
    patch(r"xrGame\level_script.cpp", [
        ('#include "portal_mod_trees.h" // portal-mod E58: falling trees\n', "after",
         '#include "portal_mod_statics.h" // portal-mod E59: poles, fences, lamps\n'),
        ('            def("trees_fell", &portal_mod_trees::lua_fell), def("trees_debug", &portal_mod_trees::lua_debug),\n', "after",
         '            def("statics_info", &portal_mod_statics::lua_info), def("statics_near", &portal_mod_statics::lua_near), // portal-mod E59\n'
         '            def("statics_break", &portal_mod_statics::lua_break), def("statics_debug", &portal_mod_statics::lua_debug),\n'),
    ])
    patch(r"xrGame\level_script.cpp", [  # (a second mark: a tree patched before E59d has the lines above already)
        ('            def("statics_break", &portal_mod_statics::lua_break), def("statics_debug", &portal_mod_statics::lua_debug),\n', "after",
         '            def("statics_probe", &portal_mod_statics::lua_probe), // portal-mod E59b: the level\'s collision in its box\n'),
    ], mark="portal-mod E59b")
    patch(r"xrGame\xrGame.vcxproj", [
        ('    <ClCompile Include="portal_mod_trees.cpp" /><!-- portal-mod E58 -->\n', "after",
         '    <ClCompile Include="portal_mod_statics.cpp" /><!-- portal-mod E59 -->\n'),
    ])


if __name__ == "__main__":
    main()

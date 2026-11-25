r"""portal-mod engine patch E58: falling trees (the user, 2026-11-25: "realistic destructibility of every object in the
world" - second of four tracks: trees and poles break and fall, crushing those under them).
  - xrGame/portal_mod_trees.cpp, .h (from tools/engine_patches/e58/): every tree of the level (an MU instance with
    flora\ shaders and a trunk in level.cform) takes damage from rounds on its trunk and from blasts ([pm_trees]); past
    its hit points it turns over its root under gravity away from the shots or the blast until it meets the ground, a
    building or another tree, bounces once and lies (a static box for its trunk); its collision triangles leave the
    static model as it starts; whoever stands where it falls is hit by its weight and speed, objects are pushed. Kept
    across level changes and with the saved game (<save>.sav.trees). level.trees_info / trees_near / trees_fell /
    trees_debug.
  - xrGame/portal_mod_destruct.cpp (tools/engine_patches/e54/, copied as E54 does): the trees ride on its hooks (a
    round on a static triangle, a blast, the update, the level's end, save and load); every level's collision gets
    three vertices far under it (g_pm_cform_sink) for the triangles that leave.
  - Layers/xrRenderPC_R4/r4_loader.cpp: the level's MU instances listed (an FLOD and its parts), a tree moved by a new
    matrix (its parts' instance data and boxes) or hidden, queued by the game and applied in CRender::Calculate
    (r2_R_calculate.cpp) once the static calc is waited - nothing walks the visuals then. The moved tree's FLOD leaves
    the static walk; R_dsgraph_structure::pm_add_trees (r__dsgraph_build.cpp) puts its parts in each pass (the main
    pass, sun cascades, lights, rain) where it is now.
  - xrGame/level_script.cpp: the Lua functions. xrGame/xrGame.vcxproj: the new file.
"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("patch_e57", HERE / "patch_e57.py")
e57 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(e57)
ENG = e57.ENG
MARK = "portal-mod E58"
SRC = HERE / "e58"


def patch(rel, edits, mark=MARK):
    e57.patch(rel, edits, mark)


def copy_trees():
    for name in ("portal_mod_trees.h", "portal_mod_trees.cpp"):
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


RENDER_TREES = r"""
// portal-mod E58: falling trees (xrGame/portal_mod_trees.cpp). Every MU instance of the level - an FLOD and its parts
// (trunk, branches, the cut; each part drawn instanced by the instance's own 3x4 matrix in tree_data) - is listed once.
// The game queues a new matrix (the parts' instance data and boxes follow, the FLOD leaves the static walk and
// R_dsgraph_structure::pm_add_trees puts the parts in each pass where they are now) or hides the tree; CRender::Calculate
// applies the queue once the static calc is waited (nothing walks the visuals then).
#include "../xrRender/FLOD.h"
struct PortalModMovedTree
{
    Fsphere sphere;
    dxRender_Visual* const* parts;
    u32 n;
};
xr_vector<PortalModMovedTree> portal_mod_moved_trees;
namespace
{
struct PmTree
{
    dxRender_Visual* lod{};
    xr_vector<dxRender_Visual*> parts;
    xr_vector<Fbox> box0; // the parts' boxes in place
    Fbox lod_box0{};
    Fmatrix xf0{};
    Fsphere sphere{};
    u32 flags{};
    int state{};
};
struct PmTreeJob
{
    u32 i;
    Fmatrix xf;
    int state;
};
xr_vector<PmTree> pm_trees;
xr_vector<PmTreeJob> pm_tree_jobs;
bool pm_trees_built{};

Fmatrix pm_tree_xf(const dxRender_Visual* v)
{
    const float* d = v->tree_data.data; // rows of the 3x4: (i.x j.x k.x c.x) (i.y j.y k.y c.y) (i.z j.z k.z c.z)
    Fmatrix m;
    m.i.set(d[0], d[4], d[8]);
    m.j.set(d[1], d[5], d[9]);
    m.k.set(d[2], d[6], d[10]);
    m.c.set(d[3], d[7], d[11]);
    m._14 = m._24 = m._34 = 0.f;
    m._44 = 1.f;
    return m;
}

void pm_tree_write(dxRender_Visual* v, const Fmatrix& m)
{
    float* d = v->tree_data.data;
    d[0] = m.i.x, d[1] = m.j.x, d[2] = m.k.x, d[3] = m.c.x;
    d[4] = m.i.y, d[5] = m.j.y, d[6] = m.k.y, d[7] = m.c.y;
    d[8] = m.i.z, d[9] = m.j.z, d[10] = m.k.z, d[11] = m.c.z;
}

void pm_trees_build()
{
    pm_trees_built = true;
    pm_trees.clear();
    for (dxRender_Visual* v : RImplementation.Visuals)
    {
        if (!v || v->Type != MT_LOD)
            continue;
        FLOD* L = smart_cast<FLOD*>(v);
        if (!L || L->children.empty())
            continue;
        bool all = true;
        for (dxRender_Visual* c : L->children)
            all = all && c && (c->Type == MT_TREE_ST || c->Type == MT_TREE_PM);
        if (!all)
            continue;
        PmTree t;
        t.lod = L;
        t.parts = L->children;
        t.lod_box0 = L->getVisData().box;
        t.xf0 = pm_tree_xf(L->children[0]);
        for (dxRender_Visual* c : L->children)
        {
            t.box0.push_back(c->getVisData().box);
            const shared_str info = c->getDebugInfo();
            LPCSTR sh = c->shader && c->shader->dbg_shader_name.size() ? c->shader->dbg_shader_name.c_str() : "";
            if (strstr(sh, "flora\\") || (info.size() && strstr(info.c_str(), "flora\\")))
                t.flags |= 1;
            if (strstr(sh, "trunk") || (info.size() && strstr(info.c_str(), "trunk")))
                t.flags |= 2;
        }
        pm_trees.push_back(std::move(t));
    }
    u32 flora = 0;
    for (const PmTree& t : pm_trees)
        flora += t.flags & 1;
    Msg("* [trees] the renderer lists %u MU instances, %u with flora shaders", (u32)pm_trees.size(), flora);
}
} // namespace

u32 portal_mod_tree_count()
{
    if (!pm_trees_built && !RImplementation.Visuals.empty())
        pm_trees_build();
    return (u32)pm_trees.size();
}

bool portal_mod_tree_get(u32 i, Fmatrix& xf, Fbox& box, u32& flags)
{
    if (i >= pm_trees.size())
        return false;
    xf = pm_trees[i].xf0;
    box = pm_trees[i].lod_box0;
    flags = pm_trees[i].flags;
    return true;
}

void portal_mod_tree_set(u32 i, const Fmatrix& xf, int state) { pm_tree_jobs.push_back(PmTreeJob{i, xf, state}); }

bool portal_mod_trees_pending() { return !pm_tree_jobs.empty(); }

void portal_mod_trees_apply()
{
    bool moved_changed = false;
    for (const PmTreeJob& j : pm_tree_jobs)
    {
        if (j.i >= pm_trees.size())
            continue;
        PmTree& t = pm_trees[j.i];
        moved_changed |= (t.state == 1) != (j.state == 1);
        t.state = j.state;
        t.lod->setRZFlag(j.state == 0);
        const Fmatrix& m = j.state == 1 ? j.xf : t.xf0;
        Fmatrix inv, D;
        inv.invert(t.xf0);
        D.mul_43(m, inv); // world in place -> world now (X-Ray's mul(A, B): B first, then A)
        for (u32 k = 0; k < t.parts.size(); ++k)
        {
            dxRender_Visual* v = t.parts[k];
            pm_tree_write(v, m);
            vis_data& vd = v->getVisData();
            vd.box.xform(t.box0[k], D);
            vd.box.getsphere(vd.sphere.P, vd.sphere.R);
        }
        Fbox b;
        b.xform(t.lod_box0, D);
        b.getsphere(t.sphere.P, t.sphere.R);
    }
    pm_tree_jobs.clear();
    if (!moved_changed && !portal_mod_moved_trees.empty())
    {
        for (auto& mt : portal_mod_moved_trees) // the spheres moved
            for (const PmTree& t : pm_trees)
                if (t.parts.data() == mt.parts)
                {
                    mt.sphere = t.sphere;
                    break;
                }
        return;
    }
    portal_mod_moved_trees.clear();
    for (const PmTree& t : pm_trees)
        if (t.state == 1)
            portal_mod_moved_trees.push_back(PortalModMovedTree{t.sphere, t.parts.data(), (u32)t.parts.size()});
}

void portal_mod_trees_unload()
{
    pm_trees.clear();
    pm_tree_jobs.clear();
    portal_mod_moved_trees.clear();
    pm_trees_built = false;
}
"""

DSGRAPH_ADD = r"""
// portal-mod E58: a falling or fallen tree (Layers/xrRenderPC_R4/r4_loader.cpp) - its FLOD is out of the static walk,
// its parts go in here where it is now
struct PortalModMovedTree
{
    Fsphere sphere;
    dxRender_Visual* const* parts;
    u32 n;
};
extern xr_vector<PortalModMovedTree> portal_mod_moved_trees;
void R_dsgraph_structure::pm_add_trees(const CFrustum& view)
{
    for (const PortalModMovedTree& t : portal_mod_moved_trees)
    {
        if (!view.testSphere_dirty(t.sphere.P, t.sphere.R))
            continue;
        if (max_render_distance > 0.f && render_position.distance_to(t.sphere.P) - t.sphere.R > max_render_distance)
            continue;
        for (u32 k = 0; k < t.n; ++k)
            r_dsgraph_insert_static(t.parts[k]);
    }
}

"""


def main():
    e57.e54.copy_module()  # portal_mod_destruct.cpp/.h: the trees ride on its hooks; the sink vertices (marked E58 there)
    e57.copy_props()
    copy_trees()
    patch(r"Layers\xrRenderPC_R4\r4_loader.cpp", [
        ("void portal_mod_render_queue_ib(bool fast, u32 ib, const u16* data, u32 count) { portal_mod_ib_jobs.push_back(PortalModIbJob{fast, ib, xr_vector<u16>(data, data + count)}); }\n",
         "after", RENDER_TREES),
        ("    // HOM\n    HOM.Unload();\n", "before",
         "    portal_mod_trees_unload(); // portal-mod E58: the trees' list goes with the visuals\n\n"),
    ])
    patch(r"Layers\xrRender\r__dsgraph_structure.h", [
        ("    void r_dsgraph_insert_static(dxRender_Visual* pVisual);\n", "after",
         "    void pm_add_trees(const CFrustum& view); // portal-mod E58: falling and fallen trees where they are now\n"),
    ])
    patch(r"Layers\xrRender\r__dsgraph_build.cpp", [
        ("void R_dsgraph_structure::add_static(dxRender_Visual* pVisual, const CFrustum& view, u32 planes)\n", "before", DSGRAPH_ADD),
        ("    if (add_dynamic)\n    {\n        // Traverse object database\n", "before",
         "    pm_add_trees(frustum); // portal-mod E58\n\n"),
    ])
    patch(r"Layers\xrRenderPC_R4\r4_R_render.cpp", [
        ("    if (!sectors_added)\n    {\n        for (const auto& r_sector : dsgraph.sector_portals_structure.Sectors)\n        {\n"
         "            dsgraph.add_static(r_sector->root(), ViewBase, ViewBase.getMask());\n        }\n    }\n", "after",
         "\n    dsgraph.pm_add_trees(ViewBase); // portal-mod E58: falling and fallen trees\n"),
    ])
    patch(r"Layers\xrRenderPC_R4\r2_R_calculate.cpp", [
        ("float g_fSCREEN;\n", "after",
         "\n// portal-mod E58: falling trees (r4_loader.cpp)\nbool portal_mod_trees_pending();\nvoid portal_mod_trees_apply();\n"),
        ('    ZoneScopedN("r2_calculate");\n', "after",
         "\n    if (portal_mod_trees_pending()) // portal-mod E58: a tree's new matrix while nothing walks the visuals\n"
         "    {\n        r_main.wait_static();\n        portal_mod_trees_apply();\n    }\n"),
    ])
    patch(r"Layers\xrRenderPC_R4\r4_loader.cpp", [
        ("void CRender::level_Unload()\n", "before", "void portal_mod_trees_unload(); // portal-mod E58b\n"),
    ], mark="portal-mod E58b")
    patch(r"xrGame\level_script.cpp", [
        ('#include "portal_mod_props.h" // portal-mod E57: breakable props\n', "after",
         '#include "portal_mod_trees.h" // portal-mod E58: falling trees\n'),
        ('            def("props_debug", &portal_mod_props::lua_debug), // portal-mod E57b: a log line for each hit on a prop\n', "after",
         '            def("trees_info", &portal_mod_trees::lua_info), def("trees_near", &portal_mod_trees::lua_near), // portal-mod E58\n'
         '            def("trees_fell", &portal_mod_trees::lua_fell), def("trees_debug", &portal_mod_trees::lua_debug),\n'),
    ])
    patch(r"xrGame\xrGame.vcxproj", [
        ('    <ClCompile Include="portal_mod_props.cpp" /><!-- portal-mod E57 -->\n', "after",
         '    <ClCompile Include="portal_mod_trees.cpp" /><!-- portal-mod E58 -->\n'),
    ])


if __name__ == "__main__":
    main()

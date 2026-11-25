r"""portal-mod engine patch E60: craters in the ground (the user, 2026-11-25: "if you shoot the ground you don't sink any
deeper afterwards"; the night task: "the most realistic destructibility in the world").
  - xrGame/portal_mod_craters.cpp, .h (from tools/engine_patches/e60/): a pool of collision triangles appended to the
    level's static model at load; a blast over earth, grass, dirt, sand or gravel digs a crater into the collision (the
    ground's triangles round it to the sink, a bowl of pool triangles in their place, the tree refitted), rounds into the
    ground dig a pit that grows with them. Kept across level changes and with the saved game (<save>.sav.craters).
    level.craters_info / craters_depth_at / craters_make.
  - xrCDB/xrCDB.h, .cpp: CDB::MODEL::refit(pool_from, sink) - the tree's bounds fitted again after triangles were moved
    in place: the nodes over the pool's triangles alone exactly, the level's own only ever grow (a triangle sunk and
    brought back later is still found); only the pool's nodes and their parents are walked.
  - xrGame/portal_mod_destruct.cpp (tools/engine_patches/e54/, copied as E54 does): the craters ride on its hooks (the
    level's collision read, a round on the ground, a blast, the update, the level's end, save and load); a crater is
    drawn as an E56 dent of fresh earth (its own bowl models, destruct_build.py's "earth" set).
  - xrGame/level_script.cpp: the Lua functions. xrGame/xrGame.vcxproj: the new file.
"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("patch_e59", HERE / "patch_e59.py")
e59 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(e59)
e57 = e59.e57
ENG = e57.ENG
MARK = "portal-mod E60"
SRC = HERE / "e60"


def patch(rel, edits, mark=MARK):
    e57.patch(rel, edits, mark)


def copy_craters():
    for name in ("portal_mod_craters.h", "portal_mod_craters.cpp"):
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


CDB_DECL = r"""    // portal-mod E60: the tree's bounds fitted again after triangles were moved in place (a crater's): the nodes over
    // triangles from pool_from on alone exactly (one at the vertex `sink` counts for nothing), the others only grow
    bool refit(size_t pool_from, u32 sink);
"""

CDB_IMPL = r"""
// portal-mod E60: the tree refitted after triangles were moved in place (portal_mod_craters: the level's ground under a
// crater sent to the sink, the pool's triangles - appended after the level's, all at the sink when the tree was built -
// brought up into its bowl). A node over pool triangles alone is fitted to them exactly (one at the sink counts for
// nothing: such a node shrinks to the sink); a node of the level's own only ever grows, so a triangle sunk and brought
// back later (a fallen tree's, a broken fence's) is still found. Only the nodes with pool triangles under them are
// walked (listed once per model: the pool is a few subtrees of the root's).
namespace
{
struct RefitPlan
{
    const void* model{};
    const void* tris{};
    size_t pool_from{}, nodes{};
    xr_vector<udword> walk; // the nodes with pool triangles under them, children before parents
    xr_vector<u8> flags; // per node: 1 pool alone, 2 empty (pool alone, all at the sink)
};
RefitPlan g_refit;
} // namespace

bool MODEL::refit(size_t pool_from, u32 sink)
{
    if (S_READY != status || !tree || pool_from >= tris_count || sink + 2 >= verts_count)
        return false;
    AABBNoLeafTree* T = static_cast<AABBNoLeafTree*>(tree->GetTree());
    if (!T || !T->GetNodes())
        return false;
    AABBNoLeafNode* nodes = const_cast<AABBNoLeafNode*>(T->GetNodes());
    const udword nb = T->GetNbNodes();
    RefitPlan& P = g_refit;
    if (P.model != this || P.tris != tris || P.pool_from != pool_from || P.nodes != nb)
    {
        P.model = this, P.tris = tris, P.pool_from = pool_from, P.nodes = nb;
        P.walk.clear();
        P.flags.assign(nb, 0);
        xr_vector<u8> any(nb, 0);
        for (udword i = nb; i--;)
        {
            const AABBNoLeafNode& n = nodes[i];
            bool has = false, alone = true;
            const auto side = [&](BOOL leaf, udword prim, const AABBNoLeafNode* c) {
                if (leaf)
                {
                    const bool pool = prim >= pool_from;
                    has = has || pool;
                    alone = alone && pool;
                }
                else
                {
                    const udword ci = udword(c - nodes);
                    has = has || any[ci];
                    alone = alone && (P.flags[ci] & 1);
                }
            };
            side(n.HasPosLeaf(), n.GetPosPrimitive(), n.GetPos());
            side(n.HasNegLeaf(), n.GetNegPrimitive(), n.GetNeg());
            any[i] = has;
            P.flags[i] = alone ? 1 : 0;
            if (has)
                P.walk.push_back(i);
        }
    }
    const IceMaths::Point sp(verts[sink].x, verts[sink].y, verts[sink].z);
    for (const udword i : P.walk)
    {
        AABBNoLeafNode& n = nodes[i];
        IceMaths::Point mn(flt_max, flt_max, flt_max), mx(-flt_max, -flt_max, -flt_max);
        bool got = false;
        const auto side = [&](BOOL leaf, udword prim, const AABBNoLeafNode* c) {
            if (leaf)
            {
                const TRI& t = tris[prim];
                if (t.verts[0] == sink)
                    return;
                for (int k = 0; k < 3; ++k)
                {
                    const Fvector& v = verts[t.verts[k]];
                    const IceMaths::Point p(v.x, v.y, v.z);
                    mn.Min(p);
                    mx.Max(p);
                }
                got = true;
            }
            else
            {
                const udword ci = udword(c - nodes);
                if (P.flags[ci] & 2)
                    return;
                IceMaths::Point a, b;
                c->mAABB.GetMin(a);
                c->mAABB.GetMax(b);
                mn.Min(a);
                mx.Max(b);
                got = true;
            }
        };
        side(n.HasPosLeaf(), n.GetPosPrimitive(), n.GetPos());
        side(n.HasNegLeaf(), n.GetNegPrimitive(), n.GetNeg());
        if (P.flags[i] & 1)
        {
            if (got)
            {
                n.mAABB.SetMinMax(mn, mx);
                P.flags[i] = 1;
            }
            else
            {
                n.mAABB.SetMinMax(sp, sp);
                P.flags[i] = 1 | 2;
            }
        }
        else if (got)
        {
            IceMaths::Point a, b;
            n.mAABB.GetMin(a);
            n.mAABB.GetMax(b);
            if (mn.x < a.x || mn.y < a.y || mn.z < a.z || mx.x > b.x || mx.y > b.y || mx.z > b.z)
            {
                a.Min(mn);
                b.Max(mx);
                n.mAABB.SetMinMax(a, b);
            }
        }
    }
    return true;
}
"""

LUA_DEFS = ('            def("craters_info", &portal_mod_craters::lua_info), def("craters_depth_at", &portal_mod_craters::lua_depth_at), // portal-mod E60\n'
            '            def("craters_make", &portal_mod_craters::lua_make), def("craters_ground", &portal_mod_craters::lua_ground),\n')


def main():
    e59.main()  # E54 (the destruction, with the craters' hooks marked E60 there) .. E59
    copy_craters()
    patch(r"xrCDB\xrCDB.h", [
        ("    u32 memory();\n", "after", CDB_DECL),
    ])
    patch(r"xrCDB\xrCDB.cpp", [
        ("RESULT& COLLIDER::r_add() { return rd.emplace_back(); }\n", "before", CDB_IMPL.lstrip("\n") + "\n"),
    ])
    patch(r"xrGame\level_script.cpp", [
        ('#include "portal_mod_statics.h" // portal-mod E59: poles, fences, lamps\n', "after",
         '#include "portal_mod_craters.h" // portal-mod E60: craters in the ground\n'),
        ('            def("statics_probe", &portal_mod_statics::lua_probe), // portal-mod E59b: the level\'s collision in its box\n', "after",
         LUA_DEFS),
    ])
    patch(r"xrGame\xrGame.vcxproj", [
        ('    <ClCompile Include="portal_mod_statics.cpp" /><!-- portal-mod E59 -->\n', "after",
         '    <ClCompile Include="portal_mod_craters.cpp" /><!-- portal-mod E60 -->\n'),
    ])


if __name__ == "__main__":
    main()

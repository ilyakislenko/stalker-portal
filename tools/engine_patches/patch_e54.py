"""portal-mod engine patch E54: destructible buildings and chips (user, 2026-11-25: "large-calibre fire chips splinters
off stone and concrete, holes in walls that are not too thick, an RPG blows things up like in real life - the whole
construction site on Wild Territory can come down").

tools/destruct_build.py cuts a building out of the level's baked files into pieces: models (meshes\\portal_mod\\destruct\\
<structure>\\p####.ogf), collision triangles, boxes, bonds and ground anchors, and which level collision and render
triangles were the building's own (levels\\<level>\\level.pmd). xrGame/portal_mod_destruct.cpp (e54/) does the rest:

  CObjectSpace::Load      the building's own triangles out of the static collision model, the pieces' in at its end
  CRender::LoadBuffers    a copy of each level index buffer the building draws from, its triangles made degenerate; it
                          goes to the GPU (CRender::Render, before the frame) when the first piece is destroyed - from
                          then on the pieces are drawn as models (until then the level's own, lightmapped building)
  AddBullet               the round's damage to walls by its ammo ([pm_destruct_ammo] in config\\portal_mod\\pm_destruct.ltx)
  StaticObjectHit         a hit on the level: chips by calibre and material; on a piece, its damage
  CExplosive::Explode     pieces within the blast radius take damage by distance; falling ones are thrown
  CLevel::OnFrame         the solver, the falling islands (ODE bodies with the pieces' boxes, no game object), the chips
  CLevel::~CLevel         everything let go before the physics world goes

A body without a game object behind it: three places in the physics dereferenced the geom's owner unchecked - a
character hit by such a body (now hit like by the ground), a movement controller's activation box and the contact
particles' debug line.

Lua: level.destruct_info() (a status line), level.destruct_explode(pos, radius, power), level.destruct_piece_at(pos),
level.destruct_piece_pos(id), level.destruct_piece_state(id) (0 standing, 1 falling, 2 gone, -1 none),
level.destruct_chips(pos, normal, damage).
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
SRC = Path(__file__).resolve().parent / "e54"
MARK = "portal-mod E54"


def patch(rel, edits, mark=MARK):
    p = ENG / rel
    raw = p.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    s = raw.decode("utf-8-sig")
    if mark in s:
        print("skip (already patched)", rel)
        return
    nl = "\r\n" if "\r\n" in s else "\n"
    for anchor, how, text in edits:
        text = text.replace("\n", nl)
        if how == "eof":
            s = s.rstrip("\r\n") + nl + text
            continue
        anchor = anchor.replace("\n", nl)
        n = s.count(anchor)
        if n != 1:
            raise SystemExit(f"{rel}: anchor found {n} times: {anchor!r}")
        i = s.index(anchor)
        if how == "replace":
            s = s[:i] + text + s[i + len(anchor):]
        else:
            at = i + len(anchor) if how == "after" else i
            s = s[:at] + text + s[at:]
    if mark not in s:
        raise SystemExit(f"{rel}: the edits do not carry the mark")
    p.write_bytes((b"\xef\xbb\xbf" if bom else b"") + s.encode("utf-8"))
    print("patched", rel)


def copy_module():
    for name in ("portal_mod_destruct.h", "portal_mod_destruct.cpp"):
        text = (SRC / name).read_text(encoding="utf-8")
        for ln, line in enumerate(text.splitlines(), 1):
            if any(ord(c) > 127 for c in line):
                raise SystemExit(f"{name}:{ln}: non-ASCII")
        out = text.replace("\r\n", "\n").replace("\n", "\r\n")
        dst = ENG / "xrGame" / name
        old = dst.read_bytes() if dst.exists() else None
        new = out.encode("ascii")
        if old != new:
            dst.write_bytes(new)
            print("copied", dst.relative_to(ENG))
        else:
            print("same", dst.relative_to(ENG))


DECL_CFORM = """// portal-mod E54: a destructible building's pieces in place of its own triangles (xrGame/portal_mod_destruct.cpp)
bool portal_mod_destruct_cform(const Fvector* verts, size_t nv, const CDB::TRI* tris, size_t nt, xr_vector<Fvector>& out_v, xr_vector<CDB::TRI>& out_t);

"""

IB_BLOCK = """// portal-mod E54: a destructible building's own triangles leave the level's index buffers when it starts to come apart.
// portal_mod_destruct_ib (xrGame/portal_mod_destruct.cpp) keeps a cut copy of the buffers it draws from; the game queues
// them here and CRender::Render writes them at the start of the next frame.
void portal_mod_destruct_ib(bool fast, u32 ib, u16* data, u32 count);
struct PortalModIbJob
{
    bool fast;
    u32 ib;
    xr_vector<u16> data;
};
xr_vector<PortalModIbJob> portal_mod_ib_jobs;
void portal_mod_render_queue_ib(bool fast, u32 ib, const u16* data, u32 count) { portal_mod_ib_jobs.push_back(PortalModIbJob{fast, ib, xr_vector<u16>(data, data + count)}); }

"""

RENDER_DECL = """struct PortalModIbJob // portal-mod E54 (r4_loader.cpp)
{
    bool fast;
    u32 ib;
    xr_vector<u16> data;
};
extern xr_vector<PortalModIbJob> portal_mod_ib_jobs;

"""

RENDER_TICK = """
    if (!portal_mod_ib_jobs.empty()) // portal-mod E54: a destructible building's own triangles out of the level's index buffers
    {
        for (const auto& j : portal_mod_ib_jobs)
        {
            auto& v = j.fast ? xIB : nIB;
            if (j.ib < v.size() && v[j.ib])
                HW.get_context(CHW::IMM_CTX_ID)->UpdateSubresource(v[j.ib], 0, nullptr, j.data.data(), 0, 0);
        }
        portal_mod_ib_jobs.clear();
    }
"""

LUA_DEFS = """            def("destruct_info", &portal_mod_destruct::lua_info), // portal-mod E54
            def("destruct_explode", &portal_mod_destruct::lua_explode), def("destruct_piece_at", &portal_mod_destruct::lua_piece_at),
            def("destruct_piece_pos", &portal_mod_destruct::lua_piece_pos), def("destruct_piece_state", &portal_mod_destruct::lua_piece_state),
            def("destruct_chips", &portal_mod_destruct::lua_chips),
"""


def main():
    copy_module()
    patch(r"xr_3da\xr_area.cpp", [
        ("void CObjectSpace::Load()\n{\n", "before", DECL_CFORM),
        ("    Static.build(verts, H.vertcount, tris, H.facecount, build_callback);\n", "replace",
         "    xr_vector<Fvector> pm_v; // portal-mod E54: a destructible building (levels\\\\<level>\\\\level.pmd)\n"
         "    xr_vector<CDB::TRI> pm_t;\n"
         "    if (portal_mod_destruct_cform(verts, H.vertcount, tris, H.facecount, pm_v, pm_t))\n"
         "        Static.build(pm_v.data(), pm_v.size(), pm_t.data(), pm_t.size(), build_callback);\n"
         "    else\n"
         "        Static.build(verts, H.vertcount, tris, H.facecount, build_callback);\n"),
    ])
    patch(r"Layers\xrRenderPC_R4\r4_loader.cpp", [
        ("void CRender::LoadBuffers(CStreamReader* base_fs, BOOL _alternative)\n", "before", IB_BLOCK),
        ("            fs->r(pData, iCount * 2);\n", "after",
         "            portal_mod_destruct_ib(_alternative != FALSE, i, (u16*)pData, iCount); // portal-mod E54\n"),
    ])
    patch(r"Layers\xrRenderPC_R4\r4_R_render.cpp", [
        ("void CRender::Render()\n{\n", "before", RENDER_DECL),
        ("    PIX_EVENT(CRender_Render);\n", "after", RENDER_TICK),
    ])
    patch(r"xrGame\Level_Bullet_Manager.h", [
        ("    float pm_frac{};\n", "after", "    float pm_destruct{}; // portal-mod E54: what the round does to a wall ([pm_destruct_ammo])\n"),
    ])
    patch(r"xrGame\Level_Bullet_Manager.cpp", [
        ('#include "portal_mod_replay.h" // portal-mod E53\n', "after", '#include "portal_mod_destruct.h" // portal-mod E54\n'),
        ("    bullet.pm_id = pm_replay::bullet_born(bullet, sender_id, sendersweapon_id, cartridge.m_ammoSect.c_str()); // portal-mod E53b, portal-mod E53c: its ammo\n",
         "after", "    bullet.pm_destruct = portal_mod_destruct::ammo_damage(cartridge.m_ammoSect.c_str()); // portal-mod E54\n"),
    ])
    patch(r"xrGame\Level_Bullet_Manager_firetrace.cpp", [
        ('#include "ai/monsters/BaseMonster/base_monster.h"\n', "after", '#include "portal_mod_destruct.h" // portal-mod E54\n'),
        ("void CBulletManager::StaticObjectHit(CBulletManager::_event& E)\n{\n", "after",
         "    portal_mod_destruct::bullet_hit(E.bullet, (u32)E.R.element, E.point, E.normal, E.tgt_material); // portal-mod E54: chips, a piece's damage\n"),
    ])
    patch(r"xrGame\Explosive.cpp", [
        ('#include "clsid_game.h"\n', "after", '#include "portal_mod_destruct.h" // portal-mod E54\n'),
        ("    OnBeforeExplosion();\n", "before",
         "    portal_mod_destruct::explosion(pos, m_fBlastRadius, m_fBlastHit, m_fBlastHitImpulse); // portal-mod E54: a building's pieces\n\n"),
    ])
    patch(r"xrGame\Level.cpp", [
        ('#include "portal_mod_replay.h" // portal-mod E53\n', "after", '#include "portal_mod_destruct.h" // portal-mod E54\n'),
        ("    pm_replay::shutdown(); // portal-mod E53: the replay closes, the recorder lets its buffer go\n", "after",
         "    portal_mod_destruct::shutdown(); // portal-mod E54: the falling pieces' bodies go before the physics world\n"),
        ("    pm_replay::on_frame(); // portal-mod E53: records the frame, or plays the open replay (its camera last)\n", "before",
         "    portal_mod_destruct::update(); // portal-mod E54: the solver, falling pieces, chips\n"),
    ])
    patch(r"xrGame\level_script.cpp", [
        ('#include "portal_mod_replay.h" // portal-mod E53\n', "after", '#include "portal_mod_destruct.h" // portal-mod E54\n'),
        ('            def("drone_fpv_hud", &drone_fpv_hud), // portal-mod E49\n', "after", LUA_DEFS),
    ])
    patch(r"xrGame\xrGame.vcxproj", [
        ('    <ClCompile Include="portal_mod_replay.cpp" /><!-- portal-mod E53 -->\n', "after",
         '    <ClCompile Include="portal_mod_destruct.cpp" /><!-- portal-mod E54 -->\n'),
    ])
    # a body with no game object behind it (a falling piece of a building)
    patch(r"xrGame\PHMovementDynamicActivate.cpp", [
        ("            if (ud1)\n            {\n                CPhysicsShell* phsl = ud1->ph_ref_object->PPhysicsShell();", "replace",
         "            if (ud1 && ud1->ph_ref_object) // portal-mod E54: a body without an object\n            {\n                CPhysicsShell* phsl = ud1->ph_ref_object->PPhysicsShell();"),
        ("            if (ud2)\n            {\n                CPhysicsShell* phsl = ud2->ph_ref_object->PPhysicsShell();", "replace",
         "            if (ud2 && ud2->ph_ref_object)\n            {\n                CPhysicsShell* phsl = ud2->ph_ref_object->PPhysicsShell();"),
    ])
    patch(r"xrGame\PHSimpleCharacterInline.h", [
        ("        VERIFY(obj);\n        if (!obj->getDestroy())\n", "replace",
         "        if (!obj) // portal-mod E54: a body without an object (a piece of a building) hits like the ground\n"
         "        {\n"
         "            m_collision_damage_info.m_contact_velocity = c_vel;\n"
         "            m_collision_damage_info.m_dmc_signum = bo1 ? 1.f : -1.f;\n"
         "            m_collision_damage_info.m_dmc_type = SCollisionDamageInfo::ctStatic;\n"
         "            m_collision_damage_info.m_damege_contact = *c;\n"
         "            m_collision_damage_info.m_hit_callback = nullptr;\n"
         "            m_collision_damage_info.m_obj_id = u16(-1);\n"
         "        }\n"
         "        else if (!obj->getDestroy())\n"),
    ])
    patch(r"xrGame\physics_game.cpp", [
        ('                        MsgDbg("! Adding collide particle for obj id=%d", data->ph_ref_object->ID());\n', "replace",
         '                        MsgDbg("! Adding collide particle for obj id=%d", data->ph_ref_object ? data->ph_ref_object->ID() : u16(-1)); // portal-mod E54\n'),
    ])


if __name__ == "__main__":
    main()

"""portal-mod engine patch E24: an NPC or a mutant moved and sped by a script - the shots' creatures on a trampoline and
out of a portal cannon.

level.portal_move_npc(id, pos, vel) puts a living NPC or mutant at pos moving at vel (m/s), as a portal's exit does to
it (E8: the character woken, its path dropped). set_npc_position stops it dead; Lua had no velocity for anyone but the
player (E17). Between two floor portals a body kept falling into one and out of the other only at the height it fell
from - with this a scene gives it more each time (the energy gag), and aims a launch at a place.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E24"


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


patch("xrGame/level_script.cpp", [
    ("#include \"PHSimpleCharacter.h\" // portal-mod E17\n", "after",
     "#include \"CustomMonster.h\" // portal-mod E24\n"
     "#include \"movement_manager.h\"\n"
     "#include \"detail_path_manager.h\"\n"),
    ("static void set_actor_velocity(Fvector v)\n", "before",
     "// portal-mod E24: an NPC or a mutant put at pos moving at vel, as out of a portal (E8)\n"
     "static void portal_move_npc(u16 id, Fvector pos, Fvector vel)\n"
     "{\n"
     "    CCustomMonster* m = smart_cast<CCustomMonster*>(Level().Objects.net_Find(id));\n"
     "    if (!m || !m->g_Alive() || m->H_Parent() || !m->character_physics_support())\n"
     "        return;\n"
     "    CPHMovementControl* mc = m->character_physics_support()->movement();\n"
     "    if (!mc || !mc->CharacterExist())\n"
     "        return;\n"
     "    Fmatrix F = m->XFORM();\n"
     "    F.c = pos;\n"
     "    m->XFORM().set(F);\n"
     "    mc->EnableCharacter();\n"
     "    mc->SetPosition(pos);\n"
     "    mc->SetVelocity(vel);\n"
     "    m->movement().detail().make_inactual();\n"
     "    if (m->animation_movement_controlled())\n"
     "        m->destroy_anim_mov_ctrl();\n"
     "}\n\n"),
    ("def(\"portal_fly_actor\", &portal_fly_actor),", "after",
     " def(\"portal_move_npc\", &portal_move_npc), // portal-mod E24"),
])

"""portal-mod engine patch E33: a monster held by the script - a puppet (the T-800 video, 2026-11-17).

The Agroprom underground's bloodsucker scene (user: "an animated scene with the bloodsucker"; memory: invisible, the
robot's HUD identifies it, a throat grab, well animated). The robot catches it by the throat mid-lunge and holds it up
in the air while it thrashes. The game cannot do that: a monster stands on its feet, its body turned by its movement
controller, and the animation is picked by its own state machine (the script's anim() knows only coarse actions).
Now from script, on any monster:
  o:puppet_cycle(name, speed) - play that cycle of its model (e.g. the bloodsucker's vampire_0, stand_damaged_0),
      speed-scaled; its own animation controller only advances it from then on. Returns the cycle's length (s).
      o:puppet_cycle("", 1) gives the animation back to the monster.
  o:puppet_pose(pos, h, p, b) - its whole transform each frame from now on: position (in the air too) and heading /
      pitch / bank (Fmatrix::setHPB: forward = (-sin h, sin p, cos h)); its character capsule follows.
  o:puppet_off() - gives the body back.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E33"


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


patch("xrGame/ai/monsters/control_animation.h", [
    ("""    void freeze();
    void unfreeze();
""", "after", """
    // portal-mod E33: a cycle the script plays (a puppet monster) - only advanced here, never replaced
    bool m_script_cycle{};
    float script_cycle(LPCSTR name, float speed);
"""),
])

patch("xrGame/ai/monsters/control_animation.cpp", [
    ("""void CControlAnimation::update_frame()
{
""", "after", """    if (m_script_cycle) // portal-mod E33: the script's cycle plays on
    {
        m_skeleton_animated->UpdateTracks();
        return;
    }

"""),
    ("""void CControlAnimation::unfreeze()
{""", "before", """// portal-mod E33: the script plays a cycle of the model ("" gives the animation back to the monster)
float CControlAnimation::script_cycle(LPCSTR name, float speed)
{
    if (!name || !name[0])
    {
        m_script_cycle = false;
        m_data.global.actual = false;
        return 0.f;
    }
    const MotionID m = m_skeleton_animated->ID_Cycle_Safe(name);
    if (!m.valid())
    {
        Msg("! portal-mod E33: no cycle [%s]", name);
        return 0.f;
    }
    m_script_cycle = true;
    CBlend* b = m_skeleton_animated->PlayCycle(m, TRUE);
    if (!b)
        return 0.f;
    b->speed *= speed;
    return b->speed > 0.f ? b->timeTotal / b->speed : 0.f;
}

"""),
])

patch("xrGame/CustomMonster.h", [
    ("""    virtual LPCSTR visual_name(CSE_Abstract* server_entity);
""", "after", """
    // portal-mod E33: the script holds the body (a puppet): its whole transform each frame
    bool m_puppet{};
    Fmatrix m_puppet_xform;
"""),
])

PUPPET = """    if (m_puppet && g_Alive()) // portal-mod E33: the script's transform, the capsule along
    {
        XFORM().set(m_puppet_xform);
        if (character_physics_support()->movement()->CharacterExist())
        {
            character_physics_support()->movement()->SetPosition(m_puppet_xform.c);
            character_physics_support()->movement()->SetVelocity(0.f, 0.f, 0.f);
        }
    }
"""

patch("xrGame/CustomMonster.cpp", [
    ("""    if (NET.empty())
    {
""", "after", PUPPET),
    ("""    update_animation_movement_controller();

    STOP_PROFILE
}""", "before", PUPPET + chr(10)),
])

patch("xrGame/script_game_object.h", [
    ("""    void set_alien_control(bool val);
""", "after", """    // portal-mod E33: a monster held by the script
    float puppet_cycle(LPCSTR anim, float speed);
    void puppet_pose(Fvector pos, float h, float p, float b);
    void puppet_off();
"""),
])

patch("xrGame/script_game_object_use2.cpp", [
    ("""void CScriptGameObject::set_manual_invisibility(bool val)
{""", "before", """// portal-mod E33: a monster held by the script (the T-800 video: the bloodsucker caught by the throat)
float CScriptGameObject::puppet_cycle(LPCSTR anim, float speed)
{
    CBaseMonster* monster = smart_cast<CBaseMonster*>(&object());
    if (!monster)
    {
        ai().script_engine().script_log(ScriptStorage::eLuaMessageTypeError, "puppet_cycle: not a monster");
        return 0.f;
    }
    return monster->control().animation().script_cycle(anim, speed);
}

void CScriptGameObject::puppet_pose(Fvector pos, float h, float p, float b)
{
    CCustomMonster* monster = smart_cast<CCustomMonster*>(&object());
    if (!monster)
    {
        ai().script_engine().script_log(ScriptStorage::eLuaMessageTypeError, "puppet_pose: not a monster");
        return;
    }
    monster->m_puppet = true;
    monster->m_puppet_xform.setHPB(h, p, b);
    monster->m_puppet_xform.c = pos;
    monster->movement().m_body.current.yaw = monster->movement().m_body.target.yaw = -h;
}

void CScriptGameObject::puppet_off()
{
    if (CCustomMonster* monster = smart_cast<CCustomMonster*>(&object()))
        monster->m_puppet = false;
}

"""),
])

patch("xrGame/script_game_object_script2.cpp", [
    ("""        .def("set_manual_invisibility", &CScriptGameObject::set_manual_invisibility)
""", "after", """        .def("puppet_cycle", &CScriptGameObject::puppet_cycle) // portal-mod E33
        .def("puppet_pose", &CScriptGameObject::puppet_pose)
        .def("puppet_off", &CScriptGameObject::puppet_off)
"""),
])

# (b) the monster's direction controller (control().update_frame, after CCustomMonster::UpdateCL) set its heading
# back each frame - the puppet showed its back whatever h was (take agr_u_map 2): the transform once more after it
patch("xrGame/ai/monsters/basemonster/base_monster.cpp", [
    ("""    control().update_frame();

    m_pPhysics_support->in_UpdateCL();
}""", "replace", """    control().update_frame();

    if (m_puppet && g_Alive()) // portal-mod E33: the script's transform over the direction controller's
        XFORM().set(m_puppet_xform);

    m_pPhysics_support->in_UpdateCL();
}"""),
])

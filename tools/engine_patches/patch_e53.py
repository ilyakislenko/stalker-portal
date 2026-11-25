"""portal-mod engine patch E53: a replay for filming (the T-800 machinima: play a take once, choose the camera later).

The module itself is tools/engine_patches/e53/portal_mod_replay.{h,cpp}; this script copies it into ogsr_engine/xrGame
(the Russian text of the hint turned into cp1251 escapes - the fonts are cp1251) and hooks it into the engine:

Recording (state, not input: X-Ray's AI and physics do not repeat): at the end of CLevel::OnFrame every object around
the player - its matrix, every bone of its model in model space, the hidden bones, a creature's eyes - goes into tracks,
with the particle systems (CParticlesObject: new pm_* members remember the parent each one was given), the sounds
playing (CSound_manager_interface::portal_mod_snapshot), the dynamic lights (IRender::portal_mod_lights), the tracers
(CBulletManager::pm_rendered), the portals, the time of day and the weather. A ring keeps the last N seconds.

Playing: Device.TimerGlobal is paused, IGame_Level::OnFrame skips Objects.Update, CPHWorld::OnFrame does not step,
GamePersistent does not update the weathers' ambient, the live sounds pause; the renderer draws only spatials with
PORTAL_MOD_STYPE_REPLAY (r4_R_render.cpp main pass, r__dsgraph_build.cpp subspaces and shadows) and only static or
replay lights (r2_R_calculate.cpp); shader time runs on its own clock (three binders). The bullet manager draws the
replay's tracers; the HUD manager draws a clean frame with the replay's hint; CLevel's input goes to the replay first.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
SRC = Path(__file__).resolve().parent / "e53"
MARK = "portal-mod E53"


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


def cp1251_escapes(src):
    """Non-ASCII characters (only in string literals here) -> \\xNN in cp1251; a literal is split ("" "") where the
    next character would be read as one more hex digit."""
    out, prev = [], False
    for ch in src:
        if ord(ch) < 128:
            if prev and ch in "0123456789abcdefABCDEF":
                out.append('" "')
            out.append(ch)
            prev = False
        else:
            out.append("".join(f"\\x{b:02X}" for b in ch.encode("cp1251")))
            prev = True
    return "".join(out)


def copy_module():
    for name in ("portal_mod_replay.h", "portal_mod_replay.cpp"):
        text = (SRC / name).read_text(encoding="utf-8")
        for ln, line in enumerate(text.splitlines(), 1):  # the comments stay ASCII: only literals carry Russian text
            code = line.split("//")[0] if '"' not in line else line
            if any(ord(c) > 127 for c in line) and '"' not in line:
                raise SystemExit(f"{name}:{ln}: non-ASCII outside a string literal")
        out = cp1251_escapes(text).replace("\r\n", "\n").replace("\n", "\r\n")
        dst = ENG / "xrGame" / name
        old = dst.read_bytes() if dst.exists() else None
        new = out.encode("ascii")
        if old != new:
            dst.write_bytes(new)
            print("copied", dst.relative_to(ENG))
        else:
            print("same", dst.relative_to(ENG))


# ---------------------------------------------------------------------------------------------------------------------
RENDER_H_STRUCT = """// portal-mod E53: a dynamic light as the replay records it (IRender::portal_mod_lights)
struct PORTAL_MOD_LIGHT_SNAP
{
    const void* id;
    int type;
    Fvector position, direction, right;
    float range, cone, virtual_size;
    Fcolor color;
    bool shadow, volumetric;
};

"""

RENDER_H_GLOBALS = """
constexpr u32 PORTAL_MOD_STYPE_REPLAY = 1u << 12; // portal-mod E53: a replay's renderable (spatial.type)
ENGINE_API extern bool portal_mod_replay; // portal-mod E53: a replay plays: only its renderables and lights are drawn
ENGINE_API extern float portal_mod_replay_shader_time; // portal-mod E53: the shaders' clock while the game's time stands
"""

R4_LIGHTS = """
// portal-mod E53: the dynamic lights around a point, for the replay's recorder (not the static ones: they are in the
// level; not the HUD's, not the parts of a shadowed omni light: the light they belong to is recorded)
void CRender::portal_mod_lights(xr_vector<PORTAL_MOD_LIGHT_SNAP>& out, const Fvector& center, float radius)
{
    xr_vector<ISpatial*> lst;
    g_SpatialSpace->q_sphere(lst, 0, STYPE_LIGHTSOURCE, center, radius);
    for (ISpatial* spatial : lst)
    {
        light* L = smart_cast<light*>(spatial->dcast_Light());
        if (!L || L->flags.bStatic || !L->flags.bActive || L->flags.bHudMode || L->flags.type == IRender_Light::OMNIPART || L->portal_mod_replay_light)
            continue;
        PORTAL_MOD_LIGHT_SNAP s;
        s.id = L;
        s.type = int(L->flags.type);
        s.position = L->position;
        s.direction = L->direction;
        s.right = L->right;
        s.range = L->range;
        s.cone = L->cone;
        s.virtual_size = L->virtual_size;
        s.color = L->color;
        s.shadow = !!L->flags.bShadow;
        s.volumetric = !!L->flags.bVolumetric;
        out.push_back(s);
    }
}
"""

SOUND_STRUCT = """// portal-mod E53: a sound playing now, as the replay records it (CSound_manager_interface::portal_mod_snapshot)
struct PORTAL_MOD_SOUND_SNAP
{
    const void* id; // the emitter
    shared_str name; // the source, as ref_sound::create takes it
    Fvector pos;
    float volume, freq, min_dist, max_dist;
    float time; // seconds since it started
    bool b2D, looped;
};

"""

SOUND_SNAPSHOT = """
// portal-mod E53: the sounds playing now, for the replay's recorder (the game's thread; the sound thread holds the lock
// while it updates the emitters)
void CSoundRender_Core::portal_mod_snapshot(xr_vector<PORTAL_MOD_SOUND_SNAP>& out)
{
    std::scoped_lock<std::mutex> lock(m_bLocked);
    for (CSoundRender_Emitter* E : s_emitters)
    {
        if (!E || !E->isPlaying() || E->iPaused != 0 || !E->owner_data)
            continue;
        CSoundRender_Source* src = E->source();
        if (!src || !src->file_name())
            continue;
        PORTAL_MOD_SOUND_SNAP s;
        s.id = E;
        s.name = src->file_name();
        s.pos = E->p_source.position;
        s.volume = E->p_source.volume;
        s.freq = E->p_source.freq;
        s.min_dist = E->p_source.min_distance;
        s.max_dist = E->p_source.max_distance;
        s.b2D = !!E->b2D;
        const auto st = E->m_current_state;
        s.looped = st == CSoundRender_Emitter::stStartingLooped || st == CSoundRender_Emitter::stPlayingLooped || st == CSoundRender_Emitter::stSimulatingLooped ||
            st == CSoundRender_Emitter::stStartingLoopedDelayed;
        s.time = fTimer_Value - E->fTimeStarted;
        if (s.time < 0.f)
            s.time = 0.f;
        out.push_back(s);
    }
}
"""

BULLET_RENDER = """    if (const auto* pm_set = pm_replay::tracers()) // portal-mod E53: a replay draws its recorded tracers, not the live bullets
    {
        if (pm_set->empty())
            return;
        UIRender->StartPrimitive((u32)pm_set->size() * 12, IUIRender::ptTriList, IUIRender::pttLIT);
        for (const auto& b : *pm_set)
        {
            float length = b.speed * float(m_dwStepTime) / 1000.f;
            if (length < m_fTracerLengthMin)
                continue;
            if (length > m_fTracerLengthMax)
                length = m_fTracerLengthMax;
            if (length > b.portal_dist)
                length = b.portal_dist;
            if (length < m_fTracerLengthMin)
                continue;
            float width = m_fTracerWidth;
            float dist2segSqr = SqrDistancePointToSegment(Device.vCameraPosition, b.pos, Fvector().mul(b.dir, length));
            if (dist2segSqr < 1.f)
            {
                if (dist2segSqr < 0.09f)
                    dist2segSqr = 0.09f;
                width *= _sqrt(dist2segSqr);
            }
            if (Device.vCameraPosition.distance_to_sqr(b.pos) < (length * length))
                length = Device.vCameraPosition.distance_to(b.pos) - 0.3f;
            if (length <= 0.f)
                continue;
            Fvector center;
            center.mad(b.pos, b.dir, -length * .5f);
            tracers.Render(b.pos, center, b.dir, length, width, b.color);
        }
        UIRender->CacheSetCullMode(IUIRender::cmNONE);
        UIRender->CacheSetXformWorld(Fidentity);
        UIRender->SetShader(*tracers.sh_Tracer);
        UIRender->FlushPrimitive();
        UIRender->CacheSetCullMode(IUIRender::cmCCW);
        return;
    }

"""

LUA_DEFS = """            // portal-mod E53: the replay for filming (portal_mod_replay.cpp)
            def("replay_record", &pm_replay::lua_record), def("replay_recording", &pm_replay::lua_recording), def("replay_ring", &pm_replay::lua_ring),
            def("replay_save_ring", &pm_replay::lua_save_ring), def("replay_open", &pm_replay::lua_open_take), def("replay_close", &pm_replay::lua_close),
            def("replay_active", &pm_replay::lua_active), def("replay_time", &pm_replay::lua_time), def("replay_length", &pm_replay::lua_length),
            def("replay_seek", &pm_replay::lua_seek), def("replay_speed", &pm_replay::lua_speed), def("replay_pause", &pm_replay::lua_pause),
            def("replay_cam", &pm_replay::lua_cam), def("replay_cam_pos", &pm_replay::lua_cam_pos), def("replay_cam_dir", &pm_replay::lua_cam_dir),
            def("replay_look_at", &pm_replay::lua_look_at), def("replay_eye", &pm_replay::lua_eye), def("replay_key_add", &pm_replay::lua_key_add),
            def("replay_key_clear", &pm_replay::lua_key_clear), def("replay_key_count", &pm_replay::lua_key_count), def("replay_path_play", &pm_replay::lua_path_play),
            def("replay_path_playing", &pm_replay::lua_path_playing), def("replay_path_save", &pm_replay::lua_path_save), def("replay_path_load", &pm_replay::lua_path_load),
            def("replay_hint", &pm_replay::lua_hint), def("replay_clock", &pm_replay::lua_clock), def("replay_info", &pm_replay::lua_info),
            def("replay_object_pos", &pm_replay::lua_object_pos), def("replay_last", &pm_replay::lua_last),
"""

INPUT_HOOK = """
    if (pm_replay::{fn}) // portal-mod E53: {why}
        return;
"""


def main():
    copy_module()

    # --- xr_3da
    patch(r"xr_3da\Render.h", [
        ("class ENGINE_API IRender_Light : public xr_resource", "before", RENDER_H_STRUCT),
        ("    virtual ~IRender_Light();\n", "after",
         "    bool portal_mod_replay_light{}; // portal-mod E53: a replay's light (drawn while the live dynamic ones are not)\n"),
        ("    virtual void RenderPortalView(const Fvector& pos, const Fvector& dir, const Fvector& top, const Fplane& clip) {} // portal-mod E2\n",
         "after",
         "    // portal-mod E53: the dynamic lights around a point, for the replay's recorder (the R4 renderer fills it)\n"
         "    virtual void portal_mod_lights(xr_vector<PORTAL_MOD_LIGHT_SNAP>& out, const Fvector& center, float radius) {}\n"),
        ("ENGINE_API extern Fmatrix portal_mod_full_std; // portal-mod E2: that view's full transform without the oblique near plane\n",
         "after", RENDER_H_GLOBALS),
    ])
    patch(r"xr_3da\Render.cpp", [
        ("ENGINE_API Fmatrix portal_mod_full_std{};\n", "after",
         "ENGINE_API bool portal_mod_replay{}; // portal-mod E53\nENGINE_API float portal_mod_replay_shader_time{}; // portal-mod E53\n"),
    ])
    patch(r"xr_3da\IGame_Level.cpp", [
        ("    VERIFY(bReady);\n    Objects.Update(false);", "replace",
         "    VERIFY(bReady);\n    if (!portal_mod_replay) // portal-mod E53: a replay plays - the objects stand\n        Objects.Update(false);"),
    ])
    # The actor is a real-time scheduled object: its shedule_Update runs every frame even with TimerGlobal stopped. Its
    # camera (with the scene camera's effector) would be applied and Device.OnCameraUpdated(true) would build the
    # frame's matrices and start the static culling for it - the replay's camera, set later in the frame, would only
    # reach mView/mProject (the world drawn from the live camera, the sky from the replay's: black).
    patch(r"xrGame\Actor.cpp", [
        ("    if (m_holder)\n        m_holder->UpdateEx(currentFOV());\n\n    Device.Statistic->cam_Update.Begin();\n"
         "    cam_Update(float(Device.dwTimeDelta) / 1000.0f, currentFOV());\n    Device.Statistic->cam_Update.End();\n\n"
         "    Device.OnCameraUpdated(true);\n", "replace",
         "    if (!portal_mod_replay) // portal-mod E53: a replay sets the camera itself (pm_replay::on_frame), the device's own\n"
         "    {                       // OnCameraUpdated after the frame builds the matrices from it\n"
         "        if (m_holder)\n            m_holder->UpdateEx(currentFOV());\n\n        Device.Statistic->cam_Update.Begin();\n"
         "        cam_Update(float(Device.dwTimeDelta) / 1000.0f, currentFOV());\n        Device.Statistic->cam_Update.End();\n\n"
         "        Device.OnCameraUpdated(true);\n    }\n"),
    ])

    # --- the renderer
    patch(r"Layers\xrRenderPC_R4\r4_R_render.cpp", [
        ("    // Traverse frustums\n    for (auto spatial : lstRenderables)\n    {\n", "after",
         "        if (portal_mod_replay && !(spatial->spatial.type & PORTAL_MOD_STYPE_REPLAY))\n"
         "            continue; // portal-mod E53: a replay draws only its puppets and particles\n\n"),
    ])
    patch(r"Layers\xrRender\r__dsgraph_build.cpp", [
        ("        // Determine visibility for dynamic part of scene\n        for (const auto spatial : lstRenderables)\n        {\n", "after",
         "            if (portal_mod_replay && !(spatial->spatial.type & PORTAL_MOD_STYPE_REPLAY))\n"
         "                continue; // portal-mod E53: a replay's subspaces and shadows - its puppets only\n\n"),
    ])
    patch(r"Layers\xrRenderPC_R4\r2_R_calculate.cpp", [
        ("        R_ASSERT(L);\n\n        //const float lod = L->get_LOD();", "replace",
         "        R_ASSERT(L);\n\n        if (portal_mod_replay && !L->flags.bStatic && !L->portal_mod_replay_light)\n"
         "            continue; // portal-mod E53: over a replay only the level's lights and the replay's own\n\n        //const float lod = L->get_LOD();"),
        ("        R_ASSERT(L);\n\n        if (Device.dwFrame == L->frame_render)", "replace",
         "        R_ASSERT(L);\n\n        if (portal_mod_replay && !L->flags.bStatic && !L->portal_mod_replay_light)\n"
         "            continue; // portal-mod E53\n\n        if (Device.dwFrame == L->frame_render)"),
    ])
    patch(r"Layers\xrRender\LightTrack.cpp", [
        ("    if (isnan(_object->renderable.xform._41) || \n        isnan(_object->renderable.xform._42) ||\n        isnan(_object->renderable.xform._43))",
         "replace",
         "    if (_object && // portal-mod E53: a replay's puppet is an IRenderable, not a CObject\n"
         "        (isnan(_object->renderable.xform._41) || isnan(_object->renderable.xform._42) || isnan(_object->renderable.xform._43)))"),
    ])
    patch(r"Layers\xrRenderPC_R4\r4.h", [
        ("    void RenderPortalView(const Fvector& pos, const Fvector& dir, const Fvector& top, const Fplane& clip) override; // portal-mod E2\n",
         "after",
         "    void portal_mod_lights(xr_vector<PORTAL_MOD_LIGHT_SNAP>& out, const Fvector& center, float radius) override; // portal-mod E53\n"),
    ])
    patch(r"Layers\xrRenderPC_R4\r4.cpp", [(None, "eof", R4_LIGHTS)])
    patch(r"Layers\xrRender\Blender_Recorder_StandartBinding.cpp", [
        ("        const float t = Device.fTimeGlobal;\n        cmd_list.set_c(C, t, t * 10, t / 10, _sin(t));", "replace",
         "        const float t = portal_mod_replay ? portal_mod_replay_shader_time : Device.fTimeGlobal; // portal-mod E53: shaders run over a replay\n"
         "        cmd_list.set_c(C, t, t * 10, t / 10, _sin(t));"),
    ])
    patch(r"Layers\xrRender\SH_Constant.cpp", [
        ("    const float t = Device.fTimeGlobal;\n    set_float(", "replace",
         "    const float t = portal_mod_replay ? portal_mod_replay_shader_time : Device.fTimeGlobal; // portal-mod E53\n    set_float("),
    ])
    patch(r"Layers\xrRender\SH_Matrix.cpp", [
        ("        float sU = 1, sV = 1, t = Device.fTimeGlobal;", "replace",
         "        float sU = 1, sV = 1, t = portal_mod_replay ? portal_mod_replay_shader_time : Device.fTimeGlobal; // portal-mod E53"),
    ])

    # --- sound
    patch(r"xrSound\Sound.h", [
        ("class XRSOUND_API CSound_manager_interface\n", "before", SOUND_STRUCT),
        ("    virtual int pause_emitters(bool val) = 0;\n", "after",
         "    virtual void portal_mod_snapshot(xr_vector<PORTAL_MOD_SOUND_SNAP>& out) {} // portal-mod E53: the sounds playing now\n"),
    ])
    patch(r"xrSound\SoundRender_Core.h", [
        ("    virtual int pause_emitters(bool val);\n", "after",
         "    void portal_mod_snapshot(xr_vector<PORTAL_MOD_SOUND_SNAP>& out) override; // portal-mod E53\n"),
    ])
    patch(r"xrSound\SoundRender_Core.cpp", [
        ("    return m_iPauseCounter;\n}\n", "after", SOUND_SNAPSHOT),
    ])

    # --- the game
    patch(r"xrGame\Level.cpp", [
        ('#include "portal_mod.h" // portal-mod E4\n', "after", '#include "portal_mod_replay.h" // portal-mod E53\n'),
        ("CLevel::~CLevel()\n{\n", "after", "    pm_replay::shutdown(); // portal-mod E53: the replay closes, the recorder lets its buffer go\n"),
        ("        g_pGamePersistent->Environment().SetGameTime(GetEnvironmentGameDayTimeSec(), game->GetEnvironmentGameTimeFactor());\n", "replace",
         "        float pm_replay_sec; // portal-mod E53: a replay's time of day\n"
         "        if (pm_replay::env_time(pm_replay_sec))\n"
         "            g_pGamePersistent->Environment().SetGameTime(pm_replay_sec, game->GetEnvironmentGameTimeFactor());\n"
         "        else\n"
         "            g_pGamePersistent->Environment().SetGameTime(GetEnvironmentGameDayTimeSec(), game->GetEnvironmentGameTimeFactor());\n"),
        ("    ShowEditor();\n}\n\nextern Flags32 dbg_net_Draw_Flags;", "before",
         "    pm_replay::on_frame(); // portal-mod E53: records the frame, or plays the open replay (its camera last)\n\n"),
    ])
    patch(r"xrGame\Level_input.cpp", [
        ('#include "HUDmanager.h"\n', "after", '#include "portal_mod_replay.h" // portal-mod E53\n'),
        ("void CLevel::IR_OnMouseWheel(int direction)\n{\n    if (Editor_MouseWheel(direction))\n        return;\n", "after",
         INPUT_HOOK.format(fn="mouse_wheel(direction)", why="FOV / the flight's speed in a replay")),
        ("void CLevel::IR_OnMouseMove(int dx, int dy)\n{\n    if (Editor_MouseMove(dx, dy))\n        return;\n", "after",
         INPUT_HOOK.format(fn="mouse_move(dx, dy)", why="the replay's camera")),
        ("void CLevel::IR_OnKeyboardPress(int key)\n{\n    if (Editor_KeyPress(key))\n        return;\n", "after",
         INPUT_HOOK.format(fn="key_press(key)", why="Insert / Home / End in the game, every key but the console's in a replay")),
        ("void CLevel::IR_OnKeyboardRelease(int key)\n{\n    if (Editor_KeyRelease(key))\n        return;\n", "after",
         INPUT_HOOK.format(fn="key_release(key)", why="a key let go that the replay took")),
        ("void CLevel::IR_OnKeyboardHold(int key)\n{\n    if (Editor_KeyHold(key))\n        return;\n", "after",
         INPUT_HOOK.format(fn="key_hold(key)", why="nothing held reaches the game in a replay")),
    ])
    patch(r"xrGame\HUDManager.cpp", [
        ('#include "portal_mod.h" // portal-mod E21\n', "after", '#include "portal_mod_replay.h" // portal-mod E53\n'),
        ("    if (HUD().GetUI()->GameIndicatorsShown() /*&& psHUD_Flags.is(HUD_DRAW | HUD_DRAW_RT)*/)", "replace",
         "    const bool pm_clean = pm_replay::clean_frame(); // portal-mod E53: a replay's frame is clean - no HUD, crosshair, hit marks\n"
         "    if (!pm_clean && HUD().GetUI()->GameIndicatorsShown() /*&& psHUD_Flags.is(HUD_DRAW | HUD_DRAW_RT)*/)"),
        ("    if (pUI)\n        pUI->Render();\n\n    Font().Render();", "replace",
         "    if (pUI && !pm_clean)\n        pUI->Render();\n\n    pm_replay::render_ui(); // portal-mod E53: the replay's hint, the REC mark\n    Font().Render();"),
    ])
    patch(r"xrGame\Level_Bullet_Manager.h", [
        ("    void CommitRenderSet(); // @ the end of frame\n    void Render();\n", "after",
         "    const BulletVec& pm_rendered() const { return m_BulletsRendered; } // portal-mod E53: the bullets drawn this frame (the replay records them)\n"),
    ])
    patch(r"xrGame\Level_Bullet_Manager.cpp", [
        ('#include "Level_Bullet_Manager.h"\n', "after", '#include "portal_mod_replay.h" // portal-mod E53\n'),
        ("    if (m_BulletsRendered.empty())\n        return;\n\n    u32 bullet_num = m_BulletsRendered.size();", "before", BULLET_RENDER),
    ])
    patch(r"xrGame\PHWorld.cpp", [
        ("void CPHWorld::OnFrame()\n{\n", "after", "    if (portal_mod_replay)\n        return; // portal-mod E53: the physics world stands while a replay plays\n"),
    ])
    patch(r"xrGame\GamePersistent.cpp", [
        ("    // update weathers ambient\n    if (!Device.Paused())\n        WeathersUpdate();", "replace",
         "    // update weathers ambient\n    if (!Device.Paused() && !portal_mod_replay) // portal-mod E53: no live ambient over a replay\n        WeathersUpdate();"),
    ])
    patch(r"xrGame\ParticlesObject.h", [
        ("    const shared_str Name();\n", "after",
         "\n    // portal-mod E53: for the replay's recorder - the last parent given (UpdateParent / SetXFORM / play_at_pos) and how,\n"
         "    // the system's serial number, when it was played (Device.dwTimeGlobal), whether on the HUD\n"
         "    Fmatrix pm_parent = Fidentity;\n    Fvector pm_vel{};\n    BOOL pm_xform{};\n    u32 pm_serial{};\n    u32 pm_born{};\n    bool pm_hud{};\n"),
    ])
    patch(r"xrGame\ParticlesObject.cpp", [
        ('#include "..\\xr_3da\\IGame_Persistent.h"\n', "after", "\nstatic std::atomic<u32> s_pm_ps_serial{}; // portal-mod E53\n"),
        ("    shedule_register();\n\n    dwLastTime = Device.dwTimeGlobal;\n}", "replace",
         "    shedule_register();\n\n    dwLastTime = Device.dwTimeGlobal;\n    pm_serial = ++s_pm_ps_serial; // portal-mod E53\n}"),
        ("    V->SetHudMode(hudMode);\n    V->Play();", "replace",
         "    V->SetHudMode(hudMode);\n    pm_hud = hudMode; // portal-mod E53\n    pm_born = Device.dwTimeGlobal;\n    V->Play();"),
        ("    V->UpdateParent(m, {}, xform);\n    V->Play();", "replace",
         "    V->UpdateParent(m, {}, xform);\n    pm_parent = m; // portal-mod E53\n    pm_vel.set(0.f, 0.f, 0.f);\n    pm_xform = xform;\n    pm_born = Device.dwTimeGlobal;\n    V->Play();"),
        ("    V->UpdateParent(m, {}, TRUE);\n    renderable.xform.set(m);", "replace",
         "    V->UpdateParent(m, {}, TRUE);\n    pm_parent = m; // portal-mod E53\n    pm_vel.set(0.f, 0.f, 0.f);\n    pm_xform = TRUE;\n    renderable.xform.set(m);"),
        ("    V->UpdateParent(m, vel, FALSE);\n", "after", "    pm_parent = m; // portal-mod E53\n    pm_vel = vel;\n    pm_xform = FALSE;\n"),
    ])
    patch(r"xrGame\inventory_item.h", [
        ("protected:\n    virtual void UpdateXForm();\n", "before",
         "public:\n    void PmUpdateXForm() { UpdateXForm(); } // portal-mod E53: the replay's recorder: the item in the hand as of this frame\n\n"),
    ])
    patch(r"xrGame\CustomMonster.h", [
        ("    int eye_bone;\n    float eye_fov;\n    float eye_range;\n", "after",
         "    void PmEye(Fvector& pos, Fvector& dir); // portal-mod E53: the eye as eye_pp_s0 has it (portal_mod_replay.cpp)\n"),
    ])
    patch(r"xrGame\level_script.cpp", [
        ('#include "portal_mod.h" // portal-mod E10\n', "after", '#include "portal_mod_replay.h" // portal-mod E53\n'),
        ('            def("drone_fpv_hud", &drone_fpv_hud), // portal-mod E49\n', "after", LUA_DEFS),
    ])
    patch(r"xrGame\xrGame.vcxproj", [
        ('    <ClCompile Include="Level.cpp" />\n', "after", '    <ClCompile Include="portal_mod_replay.cpp" /><!-- portal-mod E53 -->\n'),
    ])
    main_b()
    main_c()


# ---------------------------------------------------------------------------------------------------------------------
# E53b (on top of E53, its own mark): the replay repeats the live take exactly and in slow motion.
# - Particles: a live system steps in whole quanta of 9 ms (the effects' own step) with a random sequence of its own
#   (xrCore's Random can be pointed at another CRandom for a while), seeded at every Play - the same history whatever
#   the frame rate or the thread that stepped it; the replay re-simulates it with the same seed and quanta. Between two
#   quanta a replay's effect draws its particles moved on along their velocity (IParticleCustom::PmSetAhead): slow
#   motion down to 1/256 stays smooth.
# - Bullets: every bullet's path - its own flight time, the corners of ricochets, a portal's way in and out, where it
#   ended (the bullet manager's worker thread reports them, SBullet carries the track's id); the replay draws a bullet
#   in slow motion as a hot slug with a trail (CTracer::PmRender) and the tracers from the paths.
# - A first-person shot: the HUD's muzzle flame and smoke are recorded where the world model's muzzle is
#   (CWeapon::PmFireFrames).
# - Over a replay the rain runs on the replay's clock (slows down, stands on a pause) and the grass sways with the
#   recorded wind (CEnvironment::wind_anim); the shaders' time is the take's.
MARK_B = "portal-mod E53b"

MATH_RANDOM = """// portal-mod E53b: a sequence of one's own in place of the thread's for a while (a particle system steps with its
// own, so the replay repeats its history); returns the one it replaces
static thread_local CRandom* pm_random_cur{};
CRandom* pm_random_use(CRandom* r)
{
    CRandom* const was = pm_random_cur;
    pm_random_cur = r;
    return was;
}

CRandom& _GetRandom()
{
    thread_local static CRandom _Random{};
    return pm_random_cur ? *pm_random_cur : _Random;
}
"""

PS_RESEED = """
CRandom* pm_random_use(CRandom* r); // portal-mod E53b: xrCore/_math.cpp
static_assert(sizeof(CRandom) == sizeof(std::mt19937), "CRandom is just its mt19937");

// portal-mod E53b: a seed for every Play from the system's serial and how many times it was played (the replay's recorder
// keeps it with the track)
void CParticlesObject::pm_reseed()
{
    pm_seed = pm_serial * 2654435761u + (++pm_plays) * 40503u + 17u;
    reinterpret_cast<std::mt19937&>(pm_rng).seed(pm_seed);
}
"""

PS_DOWORK_OLD = """            IParticleCustom* V = smart_cast<IParticleCustom*>(renderable.visual);
            VERIFY(V);
            V->OnFrame(dt);
"""
PS_DOWORK_NEW = """            IParticleCustom* V = smart_cast<IParticleCustom*>(renderable.visual);
            VERIFY(V);
            // portal-mod E53b: whole quanta with the system's own random sequence; a long gap (not drawn for a while, a
            // hitch) goes in one call as before (the effect runs three steps of it and drops the rest)
            pm_acc += dt;
            const u32 pm_n = pm_acc / PM_PS_QUANTUM;
            pm_acc %= PM_PS_QUANTUM;
            if (pm_n)
            {
                CRandom* const was = pm_random_use(&pm_rng);
                if (pm_n <= 32)
                    for (u32 i = 0; i < pm_n; ++i)
                        V->OnFrame(PM_PS_QUANTUM);
                else
                    V->OnFrame(pm_n * PM_PS_QUANTUM);
                pm_random_use(was);
            }
"""

PS_PLAY_RNG = """    pm_reseed(); // portal-mod E53b
    {
        CRandom* const was = pm_random_use(&pm_rng);
        V->Play();
        pm_random_use(was);
    }
"""

EFFECT_AHEAD = """// portal-mod E53b: the replay's slow motion - the particles drawn moved on by the time since the effect's last step
void CParticleEffect::PmSetAhead(float ms)
{
    m_pm_ahead = 0.f;
    if (ms > 0.f && m_Def)
    {
        const u32 u = m_Def->GetUStep();
        if (u)
            m_pm_ahead = (float(m_MemDT) + ms) * m_Def->GetFStep() / float(u);
    }
}

"""

EFFECT_STREAM_OLD = """        Particle& m = particles[i];

        Fvector2 lt, rb;"""
EFFECT_STREAM_NEW = """        // portal-mod E53b: moved on along its velocity by the replay's time since the last step - a copy, the state stays
        Particle pm_moved;
        Particle* pm_src = &particles[i];
        if (pPE.m_pm_ahead > 0.f)
        {
            pm_moved = particles[i];
            pm_moved.pos.mad(pm_moved.vel, pPE.m_pm_ahead);
            pm_src = &pm_moved;
        }
        Particle& m = *pm_src;

        Fvector2 lt, rb;"""

GROUP_AHEAD = """void CParticleGroup::PmSetAhead(float ms) // portal-mod E53b: every effect, the particles' children too
{
    static thread_local xr_vector<dxRender_Visual*> vis;
    for (auto& item : items)
    {
        vis.clear();
        item.GetVisuals(vis);
        for (dxRender_Visual* v : vis)
            if (CParticleEffect* E = smart_cast<CParticleEffect*>(v))
                E->PmSetAhead(ms);
    }
}

"""

BULLET_STEP_OLD = """            if (!CalcBullet(rq_storage, rq_spatial, &bullet, m_dwStepTime))
            {"""
BULLET_STEP_NEW = """            const float pm_v = bullet.speed; // portal-mod E53b
            const bool pm_alive = CalcBullet(rq_storage, rq_spatial, &bullet, m_dwStepTime);
            if (bullet.pm_id) // portal-mod E53b: the replay's recorder - the bullet's own time, where it ended
            {
                if (!pm_alive)
                    pm_replay::bullet_point(bullet.pm_id, float(bullet.pm_tau) + bullet.pm_frac * float(m_dwStepTime), bullet.pos, pm_v, pm_replay::BP_END);
                bullet.pm_tau += m_dwStepTime;
            }
            if (!pm_alive)
            {"""

BULLET_PORTAL = """        if (bullet->pm_id) // portal-mod E53b: into one portal and out of the other at the same moment
        {
            const float pm_t = float(bullet->pm_tau) + (pm_full > EPS_L ? std::min(1.f, range / pm_full) : 1.f) * float(delta_time);
            pm_replay::bullet_point(bullet->pm_id, pm_t, at, pm_v, pm_replay::BP_JUMP_FROM);
            pm_replay::bullet_point(bullet->pm_id, pm_t, bullet->pos, pm_v, pm_replay::BP_JUMP_TO);
        }
"""

BULLET_CORNER = """    bullet->pm_frac = pm_full > EPS_L ? std::min(1.f, range / pm_full) : 1.f; // portal-mod E53b: the part of the step flown
    if (bullet->pm_id && bullet->flags.ricochet_was) // portal-mod E53b: a ricochet's corner (the bullet is there now)
        pm_replay::bullet_point(bullet->pm_id, float(bullet->pm_tau) + bullet->pm_frac * float(delta_time), bullet->pos, pm_v, 0);
"""

BULLET_SLUG = """            if (b.slug) // portal-mod E53b: a bullet in slow motion - drawn as the replay gives it
            {
                Fvector center;
                center.mad(b.pos, b.dir, -b.length * .5f);
                tracers.PmRender(b.pos, center, b.dir, b.length, b.width, b.argb, b.color, !!b.head);
                continue;
            }
"""

TRACER_PM = """
// portal-mod E53b: the replay's slow-motion bullet: a colour of its own (0: the tracer's), the round head optional
void CTracer::PmRender(const Fvector& pos, const Fvector& center, const Fvector& dir, float length, float width, u32 argb, u8 colorID, bool head)
{
    if (!::Render->ViewBase.testSphere_dirty((Fvector&)center, length * .5f + width))
        return;
    if (!argb)
        argb = m_aColors.empty() ? 0xffffffff : m_aColors[colorID < m_aColors.size() ? colorID : 0];
    if (head)
        FillSprite_Circle(pos, width * .5f, width * .5f, argb);
    FillSprite_Line(center, dir, width * .5f, length * .5f, argb);
}
"""

RAIN_RENEW_OLD = """        dest.dwTime_Life = Device.dwTimeGlobal + iFloor(1000.f * height / dest.fSpeed) - Device.dwTimeDelta;
        dest.dwTime_Hit = Device.dwTimeGlobal + iFloor(1000.f * height / dest.fSpeed) - Device.dwTimeDelta;
        dest.Phit.mad(dest.P, dest.D, height);
    }
    else
    {
        dest.dwTime_Life = Device.dwTimeGlobal + iFloor(1000.f * height / dest.fSpeed) - Device.dwTimeDelta;
        dest.dwTime_Hit = Device.dwTimeGlobal + iFloor(2 * 1000.f * height / dest.fSpeed) - Device.dwTimeDelta;"""
RAIN_RENEW_NEW = """        // portal-mod E53b: the rain's clock (the replay's over a replay)
        dest.dwTime_Life = PM_RAIN_MS + iFloor(1000.f * height / dest.fSpeed) - PM_RAIN_DMS;
        dest.dwTime_Hit = PM_RAIN_MS + iFloor(1000.f * height / dest.fSpeed) - PM_RAIN_DMS;
        dest.Phit.mad(dest.P, dest.D, height);
    }
    else
    {
        dest.dwTime_Life = PM_RAIN_MS + iFloor(1000.f * height / dest.fSpeed) - PM_RAIN_DMS;
        dest.dwTime_Hit = PM_RAIN_MS + iFloor(2 * 1000.f * height / dest.fSpeed) - PM_RAIN_DMS;"""

RAIN_CLOCK_H = """ENGINE_API extern u32 portal_mod_replay_rain_ms; // portal-mod E53b: the rain's clock over a replay (ms of the replay's time)
ENGINE_API extern u32 portal_mod_replay_rain_dms; // portal-mod E53b: ... and this frame's step of it
ENGINE_API extern float portal_mod_replay_rain_dt; // portal-mod E53b: ... in seconds
ENGINE_API extern Fvector portal_mod_replay_wind; // portal-mod E53b: the grass's wind (CEnvironment::wind_anim) as recorded
#define PM_RAIN_MS (portal_mod_replay ? portal_mod_replay_rain_ms : Device.dwTimeGlobal) // portal-mod E53b
#define PM_RAIN_DMS (portal_mod_replay ? portal_mod_replay_rain_dms : Device.dwTimeDelta)
#define PM_RAIN_DT (portal_mod_replay ? portal_mod_replay_rain_dt : Device.fTimeDelta)
"""


def main_b():
    p = lambda rel, edits: patch(rel, edits, MARK_B)
    p(r"xrCore\_math.cpp", [
        ("CRandom& _GetRandom()\n{\n    thread_local static CRandom _Random{};\n    return _Random;\n}\n", "replace", MATH_RANDOM),
    ])
    p(r"xr_3da\Render.h", [
        ("ENGINE_API extern float portal_mod_replay_shader_time; // portal-mod E53: the shaders' clock while the game's time stands\n",
         "after", RAIN_CLOCK_H),
    ])
    p(r"xr_3da\Render.cpp", [
        ("ENGINE_API float portal_mod_replay_shader_time{}; // portal-mod E53\n", "after",
         "ENGINE_API u32 portal_mod_replay_rain_ms{}; // portal-mod E53b\nENGINE_API u32 portal_mod_replay_rain_dms{};\n"
         "ENGINE_API float portal_mod_replay_rain_dt{};\nENGINE_API Fvector portal_mod_replay_wind{};\n"),
    ])
    p(r"xr_3da\Rain.cpp", [(RAIN_RENEW_OLD, "replace", RAIN_RENEW_NEW)])
    p(r"xr_3da\Environment.cpp", [
        ("    wind_anim.x += WindVel * WDir.x * Device.fTimeDelta;\n    wind_anim.y += WindVel * WDir.y * Device.fTimeDelta;\n"
         "    wind_anim.z += clampr(WindVel * 1.33f, 0.0f, 1.0f) * Device.fTimeDelta;\n", "replace",
         "    if (portal_mod_replay) // portal-mod E53b: over a replay the grass sways as it did in the take\n"
         "        wind_anim = portal_mod_replay_wind;\n    else\n    {\n"
         "        wind_anim.x += WindVel * WDir.x * Device.fTimeDelta;\n        wind_anim.y += WindVel * WDir.y * Device.fTimeDelta;\n"
         "        wind_anim.z += clampr(WindVel * 1.33f, 0.0f, 1.0f) * Device.fTimeDelta;\n    }\n"),
    ])
    p(r"Layers\xrRender\dxRainRender.cpp", [
        ("        float dt = Device.fTimeDelta;\n        _IndexStream& _IS", "replace",
         "        float dt = PM_RAIN_DT; // portal-mod E53b: the replay's clock over a replay\n        _IndexStream& _IS"),
        ("        if (one.dwTime_Hit < Device.dwTimeGlobal)", "replace",
         "        if (one.dwTime_Hit < PM_RAIN_MS) // portal-mod E53b"),
        ("        if (one.dwTime_Life < Device.dwTimeGlobal)", "replace", "        if (one.dwTime_Life < PM_RAIN_MS)"),
        ("        const float dt = Device.fTimeDelta;\n        one.P.mad", "replace", "        const float dt = PM_RAIN_DT;\n        one.P.mad"),
    ])
    p(r"Include\xrRender\ParticleCustom.h", [
        ("    virtual BOOL GetHudMode() = 0;\n", "after",
         "    virtual void PmSetAhead(float ms) {} // portal-mod E53b: draw the particles moved on by ms since the last step (the replay's slow motion)\n"),
    ])
    p(r"Layers\xrRender\ParticleEffect.h", [
        ("    virtual BOOL GetHudMode() { return m_RT_Flags.is(flRT_HUDmode); }\n", "after",
         "\n    // portal-mod E53b: the replay's slow motion - the particles drawn moved on along their velocity (seconds of\n"
         "    // the simulation since its last step; 0: as they are)\n    float m_pm_ahead{};\n    void PmSetAhead(float ms) override;\n"),
    ])
    p(r"Layers\xrRender\ParticleEffect.cpp", [
        ("BOOL CParticleEffect::Compile(CPEDef* def)\n{", "before", EFFECT_AHEAD),
        (EFFECT_STREAM_OLD, "replace", EFFECT_STREAM_NEW),
    ])
    p(r"Layers\xrRender\ParticleGroup.h", [
        ("    virtual void SetHudMode(BOOL b);\n    virtual BOOL GetHudMode();\n", "after",
         "    void PmSetAhead(float ms) override; // portal-mod E53b\n"),
    ])
    p(r"Layers\xrRender\ParticleGroup.cpp", [("BOOL CParticleGroup::GetHudMode()\n{", "before", GROUP_AHEAD)])
    p(r"xrGame\ParticlesObject.h", [
        ("    bool pm_hud{};\n", "after",
         "    // portal-mod E53b: the system steps in whole quanta of PM_PS_QUANTUM ms with a random sequence of its own, seeded\n"
         "    // at every Play: the same history whatever the frame rate or the thread - the replay re-simulates it exactly\n"
         "    static constexpr u32 PM_PS_QUANTUM = 9;\n    CRandom pm_rng;\n    u32 pm_acc{};\n    u32 pm_seed{};\n    u32 pm_plays{};\n"
         "    void pm_reseed();\n"),
    ])
    p(r"xrGame\ParticlesObject.cpp", [
        ("static std::atomic<u32> s_pm_ps_serial{}; // portal-mod E53\n", "after", PS_RESEED),
        ("void CParticlesObject::Play(bool hudMode)\n{\n    dwLastTime = Device.dwTimeGlobal - 33ul;\n", "replace",
         "void CParticlesObject::Play(bool hudMode)\n{\n    dwLastTime = Device.dwTimeGlobal - 3 * PM_PS_QUANTUM; // portal-mod E53b: three quanta at once (was 33 ms)\n"
         "    pm_acc = 0;\n"),
        ("void CParticlesObject::play_at_pos(const Fvector& pos, BOOL xform)\n{\n    dwLastTime = Device.dwTimeGlobal - 33ul;\n", "replace",
         "void CParticlesObject::play_at_pos(const Fvector& pos, BOOL xform)\n{\n    dwLastTime = Device.dwTimeGlobal - 3 * PM_PS_QUANTUM; // portal-mod E53b\n"
         "    pm_acc = 0;\n"),
        ("    pm_hud = hudMode; // portal-mod E53\n    pm_born = Device.dwTimeGlobal;\n    V->Play();\n", "replace",
         "    pm_hud = hudMode; // portal-mod E53\n    pm_born = Device.dwTimeGlobal;\n" + PS_PLAY_RNG),
        ("    pm_xform = xform;\n    pm_born = Device.dwTimeGlobal;\n    V->Play();\n", "replace",
         "    pm_xform = xform;\n    pm_born = Device.dwTimeGlobal;\n" + PS_PLAY_RNG),
        (PS_DOWORK_OLD, "replace", PS_DOWORK_NEW),
    ])
    p(r"xrGame\Level_Bullet_Manager.h", [
        ("    bool m_on_bullet_hit;\n", "after",
         "\n    // portal-mod E53b: the replay's recorder - the bullet's track (0: not recorded), its own flight time in ms (whole\n"
         "    // steps) and the part of the last step it flew\n    u32 pm_id{};\n    u32 pm_tau{};\n    float pm_frac{};\n"),
    ])
    p(r"xrGame\Level_Bullet_Manager.cpp", [
        ("    bullet.flags.aim_bullet = AimBullet;\n", "after",
         "    bullet.pm_id = pm_replay::bullet_born(bullet, sender_id, sendersweapon_id); // portal-mod E53b\n"),
        (BULLET_STEP_OLD, "replace", BULLET_STEP_NEW),
        ("    float delta_time_sec = float(delta_time) / 1000.f;\n    float range = bullet->speed * delta_time_sec;\n", "after",
         "    const float pm_full = range; // portal-mod E53b: the step's whole flight (the part flown: pm_frac)\n    const float pm_v = bullet->speed;\n"),
        ("        bullet->portal_dist = 0.f;\n", "after", BULLET_PORTAL),
        ("    range = std::max(EPS_L, range);\n", "after", BULLET_CORNER),
        ("        for (const auto& b : *pm_set)\n        {\n", "after", BULLET_SLUG),
    ])
    p(r"xrGame\tracer.h", [
        ("    void Render(const Fvector& pos, const Fvector& center, const Fvector& dir, float length, float width, u8 colorID);\n", "after",
         "    void PmRender(const Fvector& pos, const Fvector& center, const Fvector& dir, float length, float width, u32 argb, u8 colorID, bool head); // portal-mod E53b\n"),
    ])
    p(r"xrGame\tracer.cpp", [(None, "eof", TRACER_PM)])
    p(r"xrGame\Weapon.h", [
        ("    virtual const Fvector& get_CurrentFirePoint2() { return get_LastFP2(); }\n", "after",
         "    // portal-mod E53b: the replay's recorder - the muzzle's frame on the HUD and on the world model (a first-person\n"
         "    // shot's flame and smoke go where the world model's muzzle is); false when not on the HUD (portal_mod_replay.cpp)\n"
         "    bool PmFireFrames(Fmatrix& hud, Fmatrix& world);\n"),
    ])



# ---------------------------------------------------------------------------------------------------------------------
# E53c (on top of E53b, its own mark): the bullet camera. Every bullet's track keeps its cartridge's section (take
# format 3); the replay draws each bullet near the camera as its ammo's model (tools/bullet_ogf.py, [pm_replay_bullets]
# in pm_replay.ltx), turning with the barrel's twist, and B (level.replay_bullet_cam) rides with a bullet, the replay
# slowing down by itself. The module does the rest; here: AddBullet hands bullet_born the ammo, and the Lua names.
MARK_C = "portal-mod E53c"

LUA_DEFS_C = """            // portal-mod E53c: the bullet camera
            def("replay_bullet_cam", &pm_replay::lua_bullet_cam), def("replay_bullet_cam_at", &pm_replay::lua_bullet_cam_at),
            def("replay_bullet_cam_state", &pm_replay::lua_bullet_cam_state),
"""


def main_c():
    p = lambda rel, edits: patch(rel, edits, MARK_C)
    p(r"xrGame\Level_Bullet_Manager.cpp", [
        ("    bullet.pm_id = pm_replay::bullet_born(bullet, sender_id, sendersweapon_id); // portal-mod E53b\n", "replace",
         "    bullet.pm_id = pm_replay::bullet_born(bullet, sender_id, sendersweapon_id, cartridge.m_ammoSect.c_str()); // portal-mod E53b, portal-mod E53c: its ammo\n"),
    ])
    p(r"xrGame\level_script.cpp", [
        ('            def("replay_object_pos", &pm_replay::lua_object_pos), def("replay_last", &pm_replay::lua_last),\n', "after", LUA_DEFS_C),
    ])


if __name__ == "__main__":
    main()

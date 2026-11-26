r"""portal-mod engine patch E53d: the hands and the gun in a replay (E53), as the live game drew them.

A take records its first-person view as a channel of its own (take version 4: a list of tagged channels after the fixed
part, so another one can be added without a new version): every frame the camera as drawn (the effectors in it, the
zoom in its FOV) and every model player_hud handed the renderer - the hands, the gun, E26's mirrored second gun, E27's
copy for the other hand - with the pose of every bone and where it was drawn, the active item's section and HUD
section; E53b's HUD particles (a shot's flame and smoke, a shell) are marked and their map onto the world model kept.
The replay draws them back on its camera: F is the take's own camera (the game's, exactly), the hands on by default
there and off on every other camera; G shows / hides them; level.replay_take_cam / replay_hands / replay_hands_default
/ replay_hands_state; replay_info has hands=, hands_user=, take_cam=, hud_frames=, hud_drawn=, hud_slots=, hud_item=.
Old takes (version 2, 3) open as before, with no hands.

Files: xrGame/portal_mod_replay_hands_data.inl, xrGame/portal_mod_replay_hands.inl (new, from tools/engine_patches/e53d/,
included by portal_mod_replay.cpp); hooks: portal_mod_replay.cpp / .h, player_hud.cpp (every HUD draw through
pm_hud_add), HUDManager.cpp (Render_MAIN: the capture, the replay's hands), level_script.cpp (Lua).
Run on the combined engine (it edits the replay module in place: never run patch_e53.py again over it - its copy
would put back the module without E55's, E76's and this stage's edits).
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
SRC = Path(__file__).resolve().parent / "e53d"
MARK = "portal-mod E53d"


def cp1251_escapes(src):
    """Non-ASCII characters (only in string literals here) -> \\xNN in cp1251; a literal is split ("" "") where the
    next character would be read as one more hex digit (as patch_e53.py does)."""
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
        anchor, text = cp1251_escapes(anchor).replace("\n", nl), cp1251_escapes(text).replace("\n", nl)
        if how.startswith("all"):  # "all:N": every one of exactly N occurrences replaced
            want = int(how.split(":")[1])
            n = s.count(anchor)
            if n != want:
                raise SystemExit(f"{rel}: found {n} times, expected {want}: {anchor!r}")
            s = s.replace(anchor, text)
            continue
        n = s.count(anchor)
        if n != 1:
            raise SystemExit(f"{rel}: anchor found {n} times: {anchor!r}")
        i = s.index(anchor)
        if how == "replace":
            s = s[:i] + text + s[i + len(anchor):]
        else:
            at = i + len(anchor) if how == "after" else i
            s = s[:at] + text + s[at:]
    if MARK not in s:
        raise SystemExit(f"{rel}: the edits do not carry the mark")
    p.write_bytes((b"\xef\xbb\xbf" if bom else b"") + s.encode("utf-8"))
    print("patched", rel)


def copy_files():
    for name in ("portal_mod_replay_hands_data.inl", "portal_mod_replay_hands.inl"):
        text = (SRC / name).read_text(encoding="utf-8")
        for ln, line in enumerate(text.splitlines(), 1):
            if any(ord(c) > 127 for c in line) and '"' not in line:
                raise SystemExit(f"{name}:{ln}: non-ASCII outside a string literal")
        out = cp1251_escapes(text).replace("\r\n", "\n").replace("\n", "\r\n").encode("ascii")
        dst = ENG / "xrGame" / name
        if not dst.exists() or dst.read_bytes() != out:
            dst.write_bytes(out)
            print("copied", dst.relative_to(ENG))
        else:
            print("same", dst.relative_to(ENG))


# ---------------------------------------------------------------------------------------------------------------------
REPLAY_CPP = [
    ("CRandom* pm_random_use(CRandom* r); // E53b: xrCore/_math.cpp - the particles' random sequence in place of the thread's\n", "after",
     "extern bool g_r_dsgraph_dup_ok; // portal-mod E53d: E26b's (r__dsgraph_build.cpp) - the hands' mirrored gun drawn twice\n"
     "extern ENGINE_API float psHUD_FOV; // portal-mod E53d: the HUD's FOV as the take drew it\n"),
    ("constexpr u32 TAKE_VERSION = 3; // 2: E53b - exact particles (seeds, the frames' ms), bullets' paths, shader time, wind;\n"
     "                                // 3: E53c - every bullet's ammo (version 2 takes open too, their bullets the default)\n", "replace",
     "constexpr u32 TAKE_VERSION = 4; // 2: E53b - exact particles (seeds, the frames' ms), bullets' paths, shader time, wind;\n"
     "                                // 3: E53c - every bullet's ammo (version 2 takes open too, their bullets the default);\n"
     "                                // 4: portal-mod E53d - the channels after the fixed part (\"HND1\": the first-person\n"
     "                                // view); versions 2 and 3 open too, with no hands\n"),
    ("struct Take\n{\n    shared_str level;", "before", '#include "portal_mod_replay_hands_data.inl" // portal-mod E53d\n\n'),
    ("    xr_vector<BulletTrack> bullets;\n\n    void clear()\n    {", "replace",
     "    xr_vector<BulletTrack> bullets;\n    HandsTrack hands; // portal-mod E53d: the first-person view (channel \"HND1\")\n\n    void clear()\n    {"),
    ("        bullets.clear();\n    }\n    u16 weather_index", "replace",
     "        bullets.clear();\n        hands.clear(); // portal-mod E53d\n    }\n    u16 weather_index"),
    ("    rebuild_maps();\n}\n\nvoid recorder_frame()", "replace",
     "    T.hands.trim(cut); // portal-mod E53d\n    rebuild_maps();\n}\n\nvoid recorder_frame()"),
    ("    T.t1 = t;\n\n    CActor* actor = Actor();", "replace",
     "    T.t1 = t;\n    hands_rec_sample(T, t); // portal-mod E53d: the first-person frames drawn since, and this one to be taken\n\n"
     "    CActor* actor = Actor();"),
    ("                inv.invert(H);\n                hud_map.mul_43(W, inv);\n                hud_ok = true;\n", "after",
     "                hands_rec_map(T, t, hud_map); // portal-mod E53d: to take the HUD's particles back to the hands\n"),
    ("        k.flags = (V->IsDeferredStopped() ? PS_STOPPED : 0) | (po->pm_xform ? PS_XFORM : 0);", "replace",
     "        k.flags = (V->IsDeferredStopped() ? PS_STOPPED : 0) | (po->pm_xform ? PS_XFORM : 0) | (po->pm_hud ? PS_HUD : 0); // portal-mod E53d: PS_HUD"),
    ("        d.open = false;\n        D.bullets.push_back(std::move(d));\n    }\n}", "replace",
     "        d.open = false;\n        D.bullets.push_back(std::move(d));\n    }\n    D.hands.extract(S.hands, a, b); // portal-mod E53d\n}"),
    ("        W->w_stringZ(tr.ammo.size() ? tr.ammo.c_str() : \"\"); // E53c\n        w_vec(W, tr.pts);\n    }\n    FS.w_close(W);", "replace",
     "        W->w_stringZ(tr.ammo.size() ? tr.ammo.c_str() : \"\"); // E53c\n        w_vec(W, tr.pts);\n    }\n"
     "    // portal-mod E53d: the channels (take version 4): a count, then each as a four-letter tag, its size and its bytes\n"
     "    {\n"
     "        CMemoryWriter ch;\n"
     "        T.hands.save(&ch);\n"
     "        W->w_u32(1);\n"
     "        W->w(\"HND1\", 4);\n"
     "        W->w_u32(u32(ch.size()));\n"
     "        if (ch.size())\n"
     "            W->w(ch.pointer(), ch.size());\n"
     "    }\n"
     "    FS.w_close(W);"),
    ("        if (pmr && (ver == TAKE_VERSION || ver == 2)) // E53c: version 2 has no ammo", "replace",
     "        if (pmr && ver >= 2 && ver <= TAKE_VERSION) // E53c: version 2 has no ammo; portal-mod E53d: 2 and 3 no channels"),
    ("                ok = r_vec(F, tr.pts) && !tr.pts.empty();\n                T.bullets.push_back(std::move(tr));\n            }\n", "after",
     "            // portal-mod E53d: the channels (version 4); a tag not known here is skipped\n"
     "            const u32 nc = ok && ver >= 4 && F->elapsed() >= sizeof(u32) ? F->r_u32() : 0;\n"
     "            for (u32 i = 0; i < nc && ok; ++i)\n"
     "            {\n"
     "                if (F->elapsed() < 8)\n"
     "                {\n"
     "                    ok = false;\n"
     "                    break;\n"
     "                }\n"
     "                char tag[4];\n"
     "                F->r(tag, 4);\n"
     "                const u32 sz = F->r_u32();\n"
     "                if (sz > F->elapsed())\n"
     "                {\n"
     "                    ok = false;\n"
     "                    break;\n"
     "                }\n"
     "                if (0 == memcmp(tag, \"HND1\", 4))\n"
     "                {\n"
     "                    IReader sub(F->pointer(), sz);\n"
     "                    if (!T.hands.load(&sub))\n"
     "                    {\n"
     "                        Msg(\"! [portal_mod] replay: %s - its first-person channel is broken: no hands\", rel);\n"
     "                        T.hands.clear();\n"
     "                    }\n"
     "                }\n"
     "                F->advance(sz);\n"
     "            }\n"),
    ("        ref_light light; // a small fill light on the bullet while the camera rides with it (the films light it too)\n    } bc;\n} P;\n", "after",
     '\n#include "portal_mod_replay_hands.inl" // portal-mod E53d\n'),
    ("    CAM_EYE,\n};", "replace", "    CAM_EYE,\n    CAM_TAKE, // portal-mod E53d: the take's own camera (F)\n};"),
    ("        eye_id = P.take.objs[P.target].id;\n    for (u32 i = 0; i < P.take.objs.size(); ++i)", "replace",
     "        eye_id = P.take.objs[P.target].id;\n"
     "    if (eye_id == u16(-1))\n"
     "        eye_id = hands_hide_id(); // portal-mod E53d: the take's camera in the player's head\n"
     "    for (u32 i = 0; i < P.take.objs.size(); ++i)"),
    ("    if (!ps_eval(P.take.ps[i], t, parent, rx, vel, fl))\n        return;\n    p->V->UpdateParent", "replace",
     "    if (!ps_eval(P.take.ps[i], t, parent, rx, vel, fl))\n        return;\n"
     "    hands_ps(t, P.take.ps[i], p, parent, rx, vel, fl); // portal-mod E53d: the HUD's flame and smoke back on the hands\n"
     "    p->V->UpdateParent"),
    ("    if (!P.path_play && P.mode != CAM_EYE)\n", "replace",
     "    if (!P.path_play && P.mode != CAM_EYE && P.mode != CAM_TAKE) // portal-mod E53d: nor the take's camera\n"),
    ("    if (P.mode == CAM_EYE)\n    {\n        Fvector ep, ed;", "before",
     "    if (P.mode == CAM_TAKE) // portal-mod E53d: the take's own camera\n"
     "    {\n"
     "        if (hands_take_camera())\n"
     "            return;\n"
     "        free_from_current();\n"
     "    }\n"),
    ("    bullets_update(P.t, rate);\n    puppets_update(P.t);", "replace",
     "    bullets_update(P.t, rate);\n    hands_update(P.t); // portal-mod E53d: the take's camera and the hands\n    puppets_update(P.t);"),
    ("    P.tracers.clear();\n    P.t = P.prev_t = 0.0;", "replace",
     "    P.tracers.clear();\n    hands_open(); // portal-mod E53d\n    P.t = P.prev_t = 0.0;"),
    ("    for (BulletModel*& m : P.bmodels) // E53c\n        xr_delete(m);", "before", "    hands_close(); // portal-mod E53d\n"),
    ('"глаза"};', "replace", '"глаза", "дубль"}; // portal-mod E53d: the take\'s camera'),
    ("dik == DIK_V || dik == DIK_K))", "replace", "dik == DIK_V || dik == DIK_K || dik == DIK_F)) // portal-mod E53d: F"),
    ("    case DIK_H: P.hint = (P.hint + 1) % 3; break;", "before",
     "    case DIK_F: // portal-mod E53d: the take's own camera (the hands on it)\n"
     "        if (P.mode == CAM_TAKE)\n"
     "            free_from_current();\n"
     "        else if (!lua_take_cam(true))\n"
     "            message(\"в дубле нет камеры игры (дубль до E53d)\");\n"
     "        break;\n"
     "    case DIK_G: // portal-mod E53d: the hands and the gun on this camera: shown / hidden\n"
     "        Hands.user = hands_want() ? 0 : 1;\n"
     "        Hands.last_mode = hands_mode_key();\n"
     "        message(Hands.user ? \"руки: показаны\" : \"руки: скрыты\");\n"
     "        break;\n"),
    ("mode, P.bc.idx >= 0 ? P.bc.fov : P.fov, P.fly,", "replace",
     "mode, P.bc.idx >= 0 ? P.bc.fov : (P.mode == CAM_TAKE && Hands.cam_ok ? Hands.fov : P.fov), P.fly, // portal-mod E53d: the take's FOV\n              "),
    ("   H - подсказка\",", "replace", "   руки: %s   H - подсказка\", // portal-mod E53d: the hands"),
    ("u32(P.keys.size()), P.slot);", "replace", "u32(P.keys.size()), P.slot, Hands.drawn ? \"да\" : \"нет\");"),
    ("        };\n        F->SetColor(0xE0FFFFFF);", "replace",
     "            \"F - камера дубля (как в игре, с руками и оружием), G - руки и оружие на камере: показать / скрыть\", // portal-mod E53d\n"
     "        };\n        F->SetColor(0xE0FFFFFF);"),
    ("\"models_now=%u bcam=%d bcam_rate=%.6f bcam_ammo=%s bcam_model=%s\",", "replace",
     "\"models_now=%u bcam=%d bcam_rate=%.6f bcam_ammo=%s bcam_model=%s hands=%u hands_user=%d take_cam=%d hud_frames=%u hud_drawn=%u \"\n"
     "                  \"hud_slots=%u hud_item=%s\", // portal-mod E53d"),
    ("bc && bc->model.size() ? bc->model.c_str() : \"-\");", "replace",
     "bc && bc->model.size() ? bc->model.c_str() : \"-\",\n"
     "               P.open && Hands.drawn ? u32(Hands.draws.size()) : 0u, Hands.user, P.open && P.mode == CAM_TAKE ? 1 : 0, u32(T.hands.frames.size()),\n"
     "               Hands.frames_drawn, u32(T.hands.slots.size()), hands_item_name(T)); // portal-mod E53d"),
    ("LPCSTR lua_info()\n{", "before",
     "// portal-mod E53d: the first-person view (portal_mod_replay_hands.inl)\n"
     "void hud_capture_begin() { hands_cap_begin(); }\n"
     "void hud_capture_draw(IRenderVisual* v, const Fmatrix& m) { hands_cap_draw(v, m); }\n"
     "void hud_capture_end() { hands_cap_end(); }\n"
     "bool hud_render(u32 context_id)\n"
     "{\n"
     "    if (!P.open)\n"
     "        return false;\n"
     "    hands_render(context_id);\n"
     "    return true;\n"
     "}\n"
     "bool lua_take_cam(bool on)\n"
     "{\n"
     "    if (!P.open)\n"
     "        return false;\n"
     "    if (!on)\n"
     "    {\n"
     "        if (P.mode == CAM_TAKE)\n"
     "            free_from_current();\n"
     "        return true;\n"
     "    }\n"
     "    if (P.take.hands.frames.empty())\n"
     "        return false;\n"
     "    if (P.bc.idx >= 0)\n"
     "        bcam_stop(false);\n"
     "    P.path_play = false;\n"
     "    P.mode = CAM_TAKE;\n"
     "    P.target = -1;\n"
     "    Hands.user = -1;\n"
     "    Hands.last_mode = hands_mode_key();\n"
     "    return true;\n"
     "}\n"
     "void lua_hands(bool on)\n"
     "{\n"
     "    Hands.user = on ? 1 : 0;\n"
     "    Hands.last_mode = hands_mode_key();\n"
     "}\n"
     "void lua_hands_default()\n"
     "{\n"
     "    Hands.user = -1;\n"
     "    Hands.last_mode = hands_mode_key();\n"
     "}\n"
     "int lua_hands_state() { return P.open && Hands.drawn ? int(Hands.draws.size()) : 0; }\n\n"),
]

HANDS_ITEM_NAME = """
// replay_info: the active item of the frame shown (a replay) or of the last frame recorded (the ring)
LPCSTR hands_item_name(const Take& T)
{
    u16 it = u16(-1);
    if (P.open)
        it = Hands.item;
    else if (!T.hands.frames.empty())
        it = T.hands.frames.back().item;
    return it < T.hands.items.size() && T.hands.items[it].size() ? T.hands.items[it].c_str() : "-";
}
"""

REPLAY_H = [
    ("class IRenderable; // portal-mod E76\n", "after", "class IRenderVisual; // portal-mod E53d\n"),
    ("int lua_bullet_cam_state();\n} // namespace pm_replay", "replace",
     "int lua_bullet_cam_state();\n"
     "// portal-mod E53d: the first-person view of a take. CHUDManager::Render_MAIN: the recorder takes the camera as drawn and,\n"
     "// between begin and end, every model player_hud draws (player_hud.cpp: pm_hud_add); in a replay hud_render draws the\n"
     "// replay's hands instead of the game's HUD (true: a replay is open)\n"
     "void hud_capture_begin();\n"
     "void hud_capture_draw(IRenderVisual* v, const Fmatrix& m);\n"
     "void hud_capture_end();\n"
     "bool hud_render(u32 context_id);\n"
     "// level.replay_take_cam(on): the take's own camera, as the game drew it (false: the take has none); replay_hands(on) /\n"
     "// replay_hands_default(): the hands on this camera (by default: on on the take's camera only, off on every other);\n"
     "// replay_hands_state(): the models drawn now (0: no hands)\n"
     "bool lua_take_cam(bool on);\n"
     "void lua_hands(bool on);\n"
     "void lua_hands_default();\n"
     "int lua_hands_state();\n"
     "} // namespace pm_replay"),
]

PLAYER_HUD = [
    ("::Render->add_Visual(context_id, root, ", "all:5", "pm_hud_add(context_id, root, "),
    # the helper after (its own add_Visual is not one of them)
    ('#include "portal_mod_dualaim.h" // portal-mod E70: dual wield split targeting\n', "after",
     '#include "portal_mod_replay.h" // portal-mod E53d\n'
     "\n"
     "// portal-mod E53d: every model the HUD draws also goes to the replay's recorder (the first-person view of a take); the\n"
     "// pose is read after add_Visual, which calculates the bones\n"
     "static void pm_hud_add(u32 context_id, IRenderable* root, IRenderVisual* v, Fmatrix& m)\n"
     "{\n"
     "    ::Render->add_Visual(context_id, root, v, m);\n"
     "    pm_replay::hud_capture_draw(v, m);\n"
     "}\n"),
]

HUD_MANAGER = [
    ("void CHUDManager::Render_MAIN(u32 context_id)\n{\n    if (nullptr == pUI)\n        return;\n\n    if (!need_render_hud())\n        return;\n", "replace",
     "void CHUDManager::Render_MAIN(u32 context_id)\n{\n    if (nullptr == pUI)\n        return;\n\n"
     "    if (pm_replay::hud_render(context_id)) // portal-mod E53d: a replay draws its own hands (or none), not the game's HUD\n"
     "        return;\n"
     "    pm_replay::hud_capture_begin(); // portal-mod E53d: the recorder takes the camera and what the HUD draws now\n\n"
     "    if (!need_render_hud())\n"
     "    {\n"
     "        pm_replay::hud_capture_end(); // portal-mod E53d\n"
     "        return;\n"
     "    }\n"),
    ("        root->renderable_HUD(false);\n    }\n\n    // Render_Actor_FirstPersonBody(context_id);", "replace",
     "        root->renderable_HUD(false);\n    }\n    pm_replay::hud_capture_end(); // portal-mod E53d\n\n    // Render_Actor_FirstPersonBody(context_id);"),
]

LUA_DEFS = [
    ('            def("replay_bullet_cam_state", &pm_replay::lua_bullet_cam_state),\n', "after",
     "            // portal-mod E53d: the take's own camera and the first-person hands\n"
     '            def("replay_take_cam", &pm_replay::lua_take_cam), def("replay_hands", &pm_replay::lua_hands),\n'
     '            def("replay_hands_default", &pm_replay::lua_hands_default), def("replay_hands_state", &pm_replay::lua_hands_state),\n'),
]


def main():
    copy_files()
    edits = list(REPLAY_CPP)
    # hands_item_name goes right after the hands' include (it needs P, H and the Take)
    edits.append(('#include "portal_mod_replay_hands.inl" // portal-mod E53d\n', "after", HANDS_ITEM_NAME))
    patch(r"xrGame\portal_mod_replay.cpp", edits)
    patch(r"xrGame\portal_mod_replay.h", REPLAY_H)
    patch(r"xrGame\player_hud.cpp", PLAYER_HUD)
    patch(r"xrGame\HUDManager.cpp", HUD_MANAGER)
    patch(r"xrGame\level_script.cpp", LUA_DEFS)


if __name__ == "__main__":
    main()

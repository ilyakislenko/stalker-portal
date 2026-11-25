r"""portal-mod engine patch E76: the T-800's machine vision (the T-800 series, 2026-11-26). A key (J, pm_vision.ltx)
turns it on in the game and in a replay (E53) from any camera; My Mods' switch "vision" turns the feature off.
  - the picture graded as the user's After Effects HUD grades it (red tritone, scan lines, glow, grain, chromatic
    aberration, vignette), glitches on a hit, a lock and the boot;
  - heat: people and mutants glow by body heat from the G-buffer's heat target (depth-tested: what is in sight only), the
    dead cool; an invisible bloodsucker shows as a heat shape (its geometry stamped into the heat buffer, depth-tested);
  - brackets on every creature in sight (rays against the level), following its bones, springing on with an overshoot;
    the priority target's card typed out with the game's data (name, faction, rank, weapon, health, distance, threat);
    a lock reticle on the one under the crosshair; a kill stamp; an event log, hex and data streams, a compass tape and
    telemetry at the edges;
  - the export (Lua level.vision_export): the HUD layer alone over black with its alpha, or the plate without the HUD.
Files: xr_3da/portal_mod_vision_shared.h, xrGame/portal_mod_vision.{h,cpp}, Layers/xrRenderPC_R4/portal_mod_vision_r4.cpp
(new, from tools/engine_patches/e76/); hooks: xr_3da/Render.cpp (the shared frame), r4_rendertarget.h/.cpp and
r4_rendertarget_phase_combine.cpp (the pass before phase_pp), xrRender_R4.vcxproj, Level.cpp (OnRender: the game fills
the frame), Level_input.cpp (the key), level_script.cpp (Lua), portal_mod_replay.h/.cpp (a creature's alive flag and
health recorded in its key's spare `pad`, the puppets warm, the puppets listed for the vision), xrGame.vcxproj.
Shaders: gamedata/shaders/r3/pm_vision_*; the font: tools/vision_font.py; the words: config/portal_mod/pm_vision.ltx.
"""
import shutil
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
HERE = Path(__file__).resolve().parent
MARK = "portal-mod E76"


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


PUPPET_HOT = """    // portal-mod E76: the machine vision's heat - a creature warm while it lives (its alive flag in the key's pad since
    // E76; an older take has none: warm), the dead cooling, the robot itself barely warm, the rest cold
    u16 pm_pad{};
    float GetHotness() override
    {
        if (tr->kind == K_CREATURE)
            return !(pm_pad & 0x8000) || (pm_pad & 0x4000) ? 1.f : 0.3f;
        return tr->kind == K_ACTOR ? 0.15f : 0.f;
    }
"""

VISION_PUPPETS = """
// portal-mod E76: the creatures of the open replay for the machine vision
void vision_puppets(xr_vector<VisionPuppet>& out)
{
    out.clear();
    if (!P.open)
        return;
    for (u32 i = 0; i < P.take.objs.size() && i < P.puppets.size(); ++i)
    {
        const ObjTrack& tr = P.take.objs[i];
        Puppet* pp = P.puppets[i];
        if (!pp || !pp->in_space || !pp->K || tr.kind != K_CREATURE)
            continue;
        out.push_back({tr.id, pp->K, pp, pp->renderable.xform, pp->pm_pad, tr.visual});
    }
}
"""


def main():
    copies = [("portal_mod_vision_shared.h", r"xr_3da"), ("portal_mod_vision.h", r"xrGame"), ("portal_mod_vision.cpp", r"xrGame"),
              ("portal_mod_vision_r4.cpp", r"Layers\xrRenderPC_R4")]
    for f, d in copies:
        shutil.copyfile(HERE / "e76" / f, ENG / d / f)
        print("copied", f, "->", d)

    patch(r"xr_3da\Render.cpp", [
        ("ENGINE_API Fvector portal_mod_replay_wind{};\n", "after",
         '#include "portal_mod_vision_shared.h" // portal-mod E76: the machine vision\n'
         "ENGINE_API portal_mod_vision_frame portal_mod_vision{}; // portal-mod E76\n"),
    ])
    patch(r"Layers\xrRenderPC_R4\r4_rendertarget.h", [
        ("    CRenderTarget();\n    ~CRenderTarget();\n", "after",
         "    void phase_pm_vision(CBackend& cmd_list); // portal-mod E76: the machine vision (portal_mod_vision_r4.cpp)\n"
         "    void pm_vision_free(); // portal-mod E76\n"),
    ])
    patch(r"Layers\xrRenderPC_R4\r4_rendertarget_phase_combine.cpp", [
        ("    //\tPP-if required\n    {\n        PIX_EVENT(phase_pp);\n", "before",
         "    phase_pm_vision(cmd_list); // portal-mod E76: the machine vision (grade, heat, HUD) before the frame goes out\n\n"),
    ])
    patch(r"Layers\xrRenderPC_R4\r4_rendertarget.cpp", [
        ("CRenderTarget::~CRenderTarget()\n{\n", "after", "    pm_vision_free(); // portal-mod E76\n"),
    ])
    patch(r"Layers\xrRenderPC_R4\xrRender_R4.vcxproj", [
        ('    <ClCompile Include="r4_rendertarget_phase_PP.cpp" />\n', "after",
         '    <ClCompile Include="portal_mod_vision_r4.cpp" /><!-- portal-mod E76 -->\n'),
    ])
    patch(r"xrGame\xrGame.vcxproj", [
        ('    <ClCompile Include="portal_mod_replay.cpp" /><!-- portal-mod E53 -->\n', "after",
         '    <ClCompile Include="portal_mod_vision.cpp" /><!-- portal-mod E76 -->\n'),
    ])
    patch(r"xrGame\Level.cpp", [
        ('#include "..\\xr_3da\\xr_ioc_cmd.h"\n', "after", '#include "portal_mod_vision.h" // portal-mod E76\n'),
        ("    Render->Calculate();\n    Render->Render();\n", "before",
         "    pm_vision::before_render(); // portal-mod E76: the machine vision's frame (the camera is final here)\n"),
    ])
    patch(r"xrGame\Level_input.cpp", [
        ('#include "embedded_editor/embedded_editor_main.h"\n', "after", '#include "portal_mod_vision.h" // portal-mod E76\n'),
        ("    if (pm_replay::key_press(key)) // portal-mod E53", "before",
         "    if (pm_vision::key_press(key)) // portal-mod E76: the machine vision's key, in the game and in a replay\n"
         "        return;\n\n"),
    ])
    patch(r"xrGame\level_script.cpp", [
        ("void CLevel::script_register(lua_State* L)\n{\n", "before",
         "void pm_vision_script_register(lua_State* L); // portal-mod E76: level.vision_* (portal_mod_vision.cpp)\n"),
        ("    pm_dualaim_script_register(L); // portal-mod E70: level.dual_aim_*\n", "after",
         "    pm_vision_script_register(L); // portal-mod E76\n"),
    ])
    patch(r"xrGame\portal_mod_replay.h", [
        ("struct SBullet;\n", "after", "class IKinematics; // portal-mod E76\nclass IRenderable; // portal-mod E76\n"),
        ("bool lua_active();\n", "after",
         "// portal-mod E76: the open replay's creatures for the machine vision: id, bones, the puppet, its matrix, its key's\n"
         "// pad (0x8000 recorded, 0x4000 alive, the low bits health x 100), its model\n"
         "struct VisionPuppet\n{\n    u16 id;\n    IKinematics* K;\n    IRenderable* R;\n    Fmatrix xform;\n    u16 pad;\n"
         "    shared_str visual;\n};\nvoid vision_puppets(xr_vector<VisionPuppet>& out);\n"),
    ])
    patch(r"xrGame\portal_mod_replay.cpp", [
        ("    if (a.flags != b.flags || a.vis[0] != b.vis[0] || a.vis[1] != b.vis[1])\n        return false;\n", "after",
         "    if (a.pad != b.pad) // portal-mod E76: a creature's alive flag and health\n        return false;\n"),
        ("    k.flags = F_VISIBLE;\n    k.pos = O->XFORM().c;\n", "after",
         "    if (kind == K_CREATURE) // portal-mod E76: alive and health, for the machine vision's heat and data in a replay\n"
         "        if (CEntityAlive* ea = smart_cast<CEntityAlive*>(O))\n"
         "            k.pad = u16(0x8000 | (ea->g_Alive() ? 0x4000 : 0) | u16(iFloor(clampr(ea->GetfHealth(), 0.f, 1.f) * 100.f + 0.5f)));\n"),
        ("    bool has_mask{};\n    VisMask mask;\n", "after", PUPPET_HOT),
        ("        pp->renderable.xform = xf;\n", "after",
         "        pp->pm_pad = tr.keys[key_at(tr.keys, t)].pad; // portal-mod E76\n"),
        ("bool lua_active() { return P.open; }\n", "after", VISION_PUPPETS),
    ])
    print("E76 done")


if __name__ == "__main__":
    main()

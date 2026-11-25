"""portal-mod engine patch E54e: where a frame's time goes while a building comes down (on top of E54-E54d; the logic in
e54/portal_mod_destruct.cpp, copied to xrGame).

The frame (xr_3da/Device.cpp, CRenderDevice::on_idle) is the game's update (FrameMove: the level, the scheduler,
objects, this module) on the main thread, then the render on the main thread while the second thread runs the physics
world and sound, then the main thread waits for the second. Each part is timed into g_pm_frame_ms; the engine's own stat
timers (scheduler, objects' UpdateCL, physics collision and integration, render calc and dump, animation) run without
the stats on screen while g_pm_stat_gather is on; portal_mod_render_stats gives the last frame's draw calls (main
context, models, each sun cascade).
Lua: level.destruct_profile(true|false) - while on, a "PROFILE" line each second (mean and worst of every part) and one
for every frame over 40 ms.
"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("patch_e54", HERE / "patch_e54.py")
e54 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(e54)
MARK = "portal-mod E54e"

NOW = "std::chrono::high_resolution_clock::now()"


def main():
    e54.copy_module()
    e54.patch(r"xr_3da\Device.cpp", [
        ("u32 g_dwFPSlimit{};\n", "after",
         "// portal-mod E54e: the last frame's parts (ms) - 0 the game's update (FrameMove), 1 the render (main thread), 2 the\n"
         "// second thread's tasks (the physics world, sound), 3 the main thread waiting for them; read by the destruction's profiler\n"
         "float g_pm_frame_ms[4]{};\n"
         "BOOL g_pm_stat_gather{}; // portal-mod E54e: the engine's stat timers run without the stats on screen\n"),
        ("        if (psDeviceFlags.test(rsStatistic))\n", "replace",
         "        if (psDeviceFlags.test(rsStatistic) || g_pm_stat_gather) // portal-mod E54e\n"),
        ("            FrameMove();\n", "replace",
         f"            const auto pm_t0 = {NOW}; // portal-mod E54e\n"
         "            FrameMove();\n"
         f"            g_pm_frame_ms[0] = std::chrono::duration<float, std::milli>({NOW} - pm_t0).count();\n"),
        ("        Statistic->RenderTOTAL_Real.FrameStart();\n", "before",
         f"        const auto pm_r0 = {NOW}; // portal-mod E54e\n"),
        ("        Statistic->RenderTOTAL_Real.FrameEnd();\n", "after",
         f"        g_pm_frame_ms[1] = std::chrono::duration<float, std::milli>({NOW} - pm_r0).count(); // portal-mod E54e\n"),
        ("            SecondThreadFreeTimeLast = SecondThreadElapsedTime - SecondThreadTasksElapsedTime;\n", "after",
         "            g_pm_frame_ms[2] = float(SecondThreadTasksElapsedTime.count()); // portal-mod E54e\n"
         f"            g_pm_frame_ms[3] = std::chrono::duration<float, std::milli>({NOW} - SecondThreadEndTime).count();\n"),
    ], mark=MARK)
    e54.patch(r"Layers\xrRenderPC_R4\r4_loader.cpp", [
        ("void portal_mod_render_queue_ib(bool fast, u32 ib, const u16* data, u32 count)", "before",
         "// portal-mod E54e: the last frame's draw calls for the destruction's profiler - the main context's calls, verts,\n"
         "// models' (dynamic) and level (static) calls, then each sun cascade's calls\n"
         "void portal_mod_render_stats(u32* out)\n"
         "{\n"
         "    const auto& m = RCache.stat;\n"
         "    out[0] = m.calls;\n"
         "    out[1] = m.verts;\n"
         "    out[2] = m.r.s_dynamic.draw_calls;\n"
         "    out[3] = m.r.s_static.draw_calls;\n"
         "    for (u32 i = 0; i < 3; ++i)\n"
         "        out[4 + i] = RImplementation.r_sun.stats[i].calls;\n"
         "}\n"
         "// portal-mod E54e: which sun cascade a render context draws (-1: none) - the destruction's small pieces skip the far ones\n"
         "int portal_mod_sun_cascade(u32 context_id)\n"
         "{\n"
         "    if (RImplementation.get_context(context_id).phase != CRender::PHASE_SMAP)\n"
         "        return -1;\n"
         "    for (int i = 0; i < R__NUM_SUN_CASCADES; ++i)\n"
         "        if (RImplementation.r_sun.contexts_ids[i] == context_id)\n"
         "            return i;\n"
         "    return -1;\n"
         "}\n"),
    ], mark=MARK)
    e54.patch(r"Layers\xrRenderPC_R4\r4.h", [
        ("    render_sun r_sun;\n", "after",
         "    friend void portal_mod_render_stats(u32* out); // portal-mod E54e: the sun cascades' draw calls for the profiler\n"
         "    friend int portal_mod_sun_cascade(u32 context_id); // portal-mod E54e: which sun cascade a context draws\n"),
    ], mark=MARK)
    e54.patch(r"xrGame\level_script.cpp", [
        ('            def("destruct_info", &portal_mod_destruct::lua_info), // portal-mod E54\n', "after",
         '            def("destruct_profile", &portal_mod_destruct::lua_profile), // portal-mod E54e: frame times by part in the log\n'
         '            def("destruct_crush_immune", &portal_mod_destruct::lua_crush_immune), // portal-mod E54e: falling pieces spare it\n'
         '            def("destruct_demolish", &portal_mod_destruct::lua_demolish), // portal-mod E54e: the supports in a band go at once\n'),
    ], mark=MARK)


if __name__ == "__main__":
    main()

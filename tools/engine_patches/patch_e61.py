r"""portal-mod engine patch E61: panes of glass shatter (the night task, 2026-11-26: "the most realistic destructibility in
the world").
  - xrGame/portal_mod_statics.cpp, .h (tools/engine_patches/e59/, copied as E59 does): a new class of object, C_GLASS -
    tools/statics_build.py cuts every piece of a glas\* texture out of the level as one (a long run cut every 1.6 m) with
    the glass collision under it; a round or a blast that reaches it breaks it: its triangles leave the level (drawn and
    collision), a burst of glass over it and its sound, no body.
  - xrGame/portal_mod_destruct.cpp (tools/engine_patches/e54/): bullet_pass - glass has shoot factor 1, so the game sends
    no hit for it (the bullet only flies on); the trace's callback now hands it to the statics (queued: the trace runs on
    the bullets' thread, the queue is taken at their next update).
  - xrGame/Level_bullet_manager_firetrace.cpp: the call in the trace's "passes whole" branch.
"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("patch_e60", HERE / "patch_e60.py")
e60 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(e60)
e57 = e60.e57
MARK = "portal-mod E61"


def patch(rel, edits, mark=MARK):
    e57.patch(rel, edits, mark)


def main():
    e60.main()  # E54 .. E60 (the statics module with its E61 glass, the destruction module with bullet_pass)
    patch(r"xrGame\Level_bullet_manager_firetrace.cpp", [
        ("            pData->bStopTracing = false;\n        }\n        else\n"
         "            Level().BulletManager().RegisterEvent(EVENT_HIT, FALSE, bullet, end_point, result, hit_material_idx);\n",
         "replace",
         "            pData->bStopTracing = false;\n"
         "            portal_mod_destruct::bullet_pass(*bullet, (u32)result.element, end_point); // portal-mod E61: a pane of glass breaks\n"
         "        }\n        else\n"
         "            Level().BulletManager().RegisterEvent(EVENT_HIT, FALSE, bullet, end_point, result, hit_material_idx);\n"),
    ])


if __name__ == "__main__":
    main()

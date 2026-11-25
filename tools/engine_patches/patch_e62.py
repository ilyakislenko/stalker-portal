r"""portal-mod engine patch E62: breaches - a blast at a wall opens it (the night task, 2026-11-26: "the most realistic
destructibility in the world"; buildings).
  - xrGame/portal_mod_destruct.cpp (tools/engine_patches/e54/, copied as E54 does): breach_blast - the nearest flat face
    of stone, concrete, brick or wood within breach_reach of a blast, the wall no thicker than breach_max_thickness, gets
    a hole through it (an E54b hole: drawn by the shaders, bullets fly through) as wide as the blast's hit and its
    distance give, kept off the floor and the ceiling; another blast there widens it. A breach is not merged into by
    rounds nor dropped for a new round's hole.
  - xrGame/portal_mod_craters.cpp (tools/engine_patches/e60/): breach - the wall's faces cut out of the collision in a
    square inside the hole (the pool's triangles take their parts outside it, the tree refitted), so whoever fits walks
    through; kept and saved with the craters (.sav.craters v2: each one's kind).
  - xrGame/portal_mod_statics.cpp (tools/engine_patches/e59/): owns(tri) - a pole's, fence piece's, lamp's or pane's
    triangle (a breach leaves those alone: they break their own way).
Nothing else in the tree: the modules are copied by the chain (E54 .. E61).
"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("patch_e61", HERE / "patch_e61.py")
e61 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(e61)


def main():
    e61.main()  # E54 .. E61 (the modules with their E62 parts)


if __name__ == "__main__":
    main()

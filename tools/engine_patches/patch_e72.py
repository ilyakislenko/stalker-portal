r"""portal-mod engine patch E72: vehicles break what they ram (the night of 2026-11-26, a task from the main session:
"driving our cars into destructible things breaks them by impact speed and mass").
  - xrGame/portal_mod_ram.cpp, .h (from tools/engine_patches/e72/): every frame a moving car's box, swept ahead along
    its velocity, is tested against the level's collision; a pole, fence piece or lamp (E59), a tree's trunk (E58) or a
    destructible building's piece (E54) in it is weighed against the car's energy into that face and broken just before
    the car gets there (through the modules' own public calls - their files are not touched), the car paying the energy
    and a dent; physics props (E57) the car strikes take a blow by the contact's energy, a door or gate leaf ("door"
    joint) is torn off its hinge or rail. [pm_ram] in config\portal_mod\pm_ram.ltx; My Mods' switch "ram".
  - xrGame/Car.cpp: CCar::UpdateCL and CCar::UpdateEx call portal_mod_ram::car_update (once a frame per car).
  - xrGame/level_script.cpp: level.ram_info / ram_events / ram_debug; level.pm_feature_set("ram", on) and
    level.pm_feature("ram") reach the new switch (E55's own list is left as it is).
  - xrGame/xrGame.vcxproj: the new file.
"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("patch_e57", HERE / "patch_e57.py")
e57 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(e57)
ENG = e57.ENG
MARK = "portal-mod E72"
SRC = HERE / "e72"


def patch(rel, edits, mark=MARK):
    e57.patch(rel, edits, mark)


def copy_ram():
    for name in ("portal_mod_ram.h", "portal_mod_ram.cpp"):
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


def main():
    copy_ram()
    patch(r"xrGame\Car.cpp", [
        ('#include "script_game_object.h"\n', "after",
         '#include "portal_mod_ram.h" // portal-mod E72: vehicles break what they ram\n'),
        ("    ASCUpdate();\n", "after",
         "    portal_mod_ram::car_update(this); // portal-mod E72: what it is about to ram (once a frame)\n"),
        ("    VisualUpdate(fov);\n", "before",
         "    portal_mod_ram::car_update(this); // portal-mod E72 (driven: the actor's camera update)\n"),
    ])
    patch(r"xrGame\level_script.cpp", [
        ('#include "portal_mod_features.h" // portal-mod E55: My Mods\' switches\n', "after",
         '#include "portal_mod_ram.h" // portal-mod E72: vehicles break what they ram\n'),
        ("static void pm_feature_set(LPCSTR name, bool on)\n{\n", "after",
         "    if (portal_mod_ram::feature_set(name, on)) // portal-mod E72: \"ram\" is the ramming's own switch\n        return;\n"),
        ("static bool pm_feature(LPCSTR name)\n{\n", "after",
         "    if (name && !xr_strcmp(name, \"ram\")) // portal-mod E72\n        return portal_mod_ram::enabled();\n"),
        ('            def("pm_feature_set", &pm_feature_set), def("pm_feature", &pm_feature), def("pm_use_holder", &pm_use_holder), // portal-mod E55\n',
         "after",
         '            def("ram_info", &portal_mod_ram::lua_info), def("ram_events", &portal_mod_ram::lua_events), // portal-mod E72\n'
         '            def("ram_debug", &portal_mod_ram::lua_debug),\n'),
    ])
    patch(r"xrGame\xrGame.vcxproj", [
        ('    <ClCompile Include="portal_mod_props.cpp" /><!-- portal-mod E57 -->\n', "after",
         '    <ClCompile Include="portal_mod_ram.cpp" /><!-- portal-mod E72 -->\n'),
    ])


if __name__ == "__main__":
    main()

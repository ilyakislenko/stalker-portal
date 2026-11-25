r"""portal-mod engine patch E57: breakable physics props (the user, 2026-11-25: "realistic destructibility of every object
in the world" - first of four tracks: crates, barrels, bottles, furniture).
  - xrGame/portal_mod_props.cpp, .h (from tools/engine_patches/e57/): a physics prop whose model tools/props_build.py cut
    (meshes\portal_mod\props\props.bin) takes damage from rounds, blasts and blows ([pm_props]: hit points by material and
    size); past them it breaks - its scripts get its death (a loot box drops its loot), the object goes for good, its
    pieces fly as bodies of their own (one box each, the prop's game material), clatter, lie a while and sink away. Wood
    and stone throw splinters where rounds hit. A prop a hit has thrown breaks on a hard landing. My Mods' "destruct"
    switch (E55) stops it. level.props_info / props_break(id) / props_near(pos, r) /
    props_debug(on). A blast (portal_mod_destruct::explosion) damages every prop in its reach (round what stands between).
  - xrGame/PhysicObject.cpp, .h: CPhysicObject::Hit - the impulse as before, then portal_mod_props::hit.
  - xrGame/portal_mod_destruct.cpp, .h (tools/engine_patches/e54/, copied as E54 does): the props' update and reset ride
    on the destruction's (CLevel::OnFrame; the level's end before the physics world; a save loaded); chips() for the
    splinters.
  - xrGame/level_script.cpp: the Lua functions. xrGame/xrGame.vcxproj: the new file.
"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("patch_e54", HERE / "patch_e54.py")
e54 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(e54)
ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E57"
SRC = HERE / "e57"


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


def copy_props():
    for name in ("portal_mod_props.h", "portal_mod_props.cpp"):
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
    e54.copy_module()  # portal_mod_destruct.cpp/.h: the props' update, reset and chips (marked E57 there)
    copy_props()
    patch(r"xrGame\PhysicObject.h", [
        ("    virtual void UpdateCL();\n", "after",
         "    virtual void Hit(SHit* pHDS); // portal-mod E57: breakable props (portal_mod_props.cpp)\n"),
    ])
    patch(r"xrGame\PhysicObject.cpp", [
        ('#include "game_object_space.h"\n', "after",
         '#include "portal_mod_props.h" // portal-mod E57: breakable props\n'),
        ("CPhysicObject::CPhysicObject(void)\n", "before",
         "// portal-mod E57: the impulse as before (CPhysicsShellHolder::Hit), then the damage that may break it\n"
         "void CPhysicObject::Hit(SHit* pHDS)\n"
         "{\n"
         "    inherited::Hit(pHDS);\n"
         "    portal_mod_props::hit(this, *pHDS);\n"
         "}\n\n"),
    ])
    patch(r"xrGame\level_script.cpp", [
        ('#include "portal_mod_features.h" // portal-mod E55: My Mods\' switches\n', "after",
         '#include "portal_mod_props.h" // portal-mod E57: breakable props\n'),
        ('            def("destruct_wall_probe", &portal_mod_destruct::lua_wall_probe), // portal-mod E54b\n', "after",
         '            def("props_info", &portal_mod_props::lua_info), def("props_break", &portal_mod_props::lua_break), // portal-mod E57\n'
         '            def("props_near", &portal_mod_props::lua_near),\n'),
    ])
    patch(r"xrGame\level_script.cpp", [
        ('            def("props_near", &portal_mod_props::lua_near),\n', "after",
         '            def("props_debug", &portal_mod_props::lua_debug), // portal-mod E57b: a log line for each hit on a prop\n'),
    ], mark="portal-mod E57b")
    patch(r"xrGame\xrGame.vcxproj", [
        ('    <ClCompile Include="portal_mod_destruct.cpp" /><!-- portal-mod E54 -->\n', "after",
         '    <ClCompile Include="portal_mod_props.cpp" /><!-- portal-mod E57 -->\n'),
    ])


if __name__ == "__main__":
    main()

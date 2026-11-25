"""portal-mod E37 (user 2026-11-18: "both arms are held out in the stance now, but the rifle is only in one hand, the
other fires out of thin air - add the second model"): E36's second gun in the left hand was never drawn - the render
graph takes a visual once a pass (r_dsgraph_insert_dynamic's marker), so the second add_Visual of the same model was
dropped. E26b's flag (g_r_dsgraph_dup_ok) lets it in, as the first person's second gun does.
Usage: python tools/engine_patches/patch_e37.py, then tools/build_ogsr.cmd.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E37"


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


patch("xrGame/Weapon.cpp", [
    ("""            Fmatrix m2 = XFORM();
            m2.c.add(Fvector().sub(l, r));
            ::Render->add_Visual(context_id, root, Visual(), m2);
""", "replace", """            Fmatrix m2 = XFORM();
            m2.c.add(Fvector().sub(l, r));
            // portal-mod E37: the render graph takes a visual once a pass - the second copy let in (E26b's flag)
            extern bool g_r_dsgraph_dup_ok;
            g_r_dsgraph_dup_ok = true;
            ::Render->add_Visual(context_id, root, Visual(), m2);
            g_r_dsgraph_dup_ok = false;
"""),
])

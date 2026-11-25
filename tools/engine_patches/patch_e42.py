"""portal-mod engine patch E42: E41's carried prop no longer shoves the robot (the T-800 video, 2026-11-23).

heli_gun_rip takes 07-10: with the gun's prop held at its hands (level.portal_pose_object(..., collide = false)) the
robot slid back 1.3 m while it stood up. E41's "out of collisions" was CPHObject::collision_disable - only the
spatial unregistered, so nothing finds the prop, but the prop's own Collide() still finds the actor's character and its
fixed (infinitely heavy) body pushes it away. collide false now also sets the shell's collide-class bits to ignore
characters and dynamic bodies (CPHShell::DisableCharacterCollision / SetIgnoreDynamic: cbNCClassCharacter,
cbNCClassDynamic); collide true clears both bits again and registers it back.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E42"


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


patch("xrGame/level_script.cpp", [
    ("""#include "PhysicsShellHolder.h" // portal-mod E41
#include "PhysicsShell.h"
""", "after", """#include "PHObject.h" // portal-mod E42
"""),
    ("""    if (collide)
        sh->EnableCollision();
    else
        sh->DisableCollision();
    sh->SetGlTransformDynamic(m);""", "replace", """    // portal-mod E42: out of the spatial alone, the prop's own collision pass still found the actor and its fixed body
    // shoved it - the collide-class bits (CPHCollideValidator's private cbNCClassDynamic 1 << 3, cbNCClassCharacter
    // 1 << 5) make it ignore characters and dynamic bodies too
    constexpr CLClassBits ignore_bits = (1u << 3) | (1u << 5);
    if (auto* pho = dynamic_cast<CPHObject*>(sh))
        pho->collide_class_bits().set(ignore_bits, !collide);
    if (collide)
        sh->EnableCollision();
    else
        sh->DisableCollision();
    sh->SetGlTransformDynamic(m);"""),
])

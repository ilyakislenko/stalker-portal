"""portal-mod engine patch E41: a scene holds a physics object at a point and turned a given way (the T-800 video,
2026-11-23).

User (the Mi-24 nose gun take): "the gun just lies there and then is instantly in the Terminator's hands - he should
tear it off and then lift it". The robot's hands carry the gun's prop (a physic_object) frame by frame: wrenched up off
the wreck's mount, then lifted with the body as it stands up. Scripts can only push a body with forces; now

  level.portal_pose_object(id, pos, dir, up, collide)

puts a physics object's shell where its +z points along dir and its +y toward up, with its origin at pos: the bodies
moved there (CPHShell::SetGlTransformDynamic, which also restarts the render's interpolation - no lag, no blend from
the old place), the velocities zeroed, the object's XFORM set the same frame. collide false takes the shell out of
collisions (the actor's capsule passes through what it carries), true puts it back. A fixed body (element:fix()) stays
where it is put; a free one falls from there on the next step unless posed again.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E41"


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
    ("""#include "CustomMonster.h" // portal-mod E24
""", "after", """#include "PhysicsShellHolder.h" // portal-mod E41
#include "PhysicsShell.h"
"""),
    ("""static void set_actor_velocity(Fvector v)
{""", "before", """// portal-mod E41: a physics object (a scene's prop) held at pos, its +z along dir and +y toward up: the shell's bodies
// put there with the interpolation restarted, the velocities zeroed; collide false lets the actor through it
static void portal_pose_object(u16 id, Fvector pos, Fvector dir, Fvector up, bool collide)
{
    auto* o = smart_cast<CPhysicsShellHolder*>(Level().Objects.net_Find(id));
    if (!o || o->H_Parent())
        return;
    CPhysicsShell* sh = o->PPhysicsShell();
    if (!sh || !sh->isActive())
        return;
    Fvector k = dir, i, j;
    if (k.square_magnitude() < EPS)
        return;
    k.normalize();
    i.crossproduct(up, k);
    if (i.square_magnitude() < EPS)
        i.crossproduct(Fvector().set(0.f, 0.f, 1.f), k);
    if (i.square_magnitude() < EPS)
        i.crossproduct(Fvector().set(1.f, 0.f, 0.f), k);
    i.normalize();
    j.crossproduct(k, i);
    Fmatrix m;
    m.set(i, j, k, pos);
    if (collide)
        sh->EnableCollision();
    else
        sh->DisableCollision();
    sh->SetGlTransformDynamic(m);
    sh->set_LinearVel(Fvector().set(0.f, 0.f, 0.f));
    sh->set_AngularVel(Fvector().set(0.f, 0.f, 0.f));
    o->XFORM().set(m);
}

"""),
    ("""            def("actor_tp_dual", &actor_tp_dual), // portal-mod E36
""", "after", """            def("portal_pose_object", &portal_pose_object), // portal-mod E41
"""),
])

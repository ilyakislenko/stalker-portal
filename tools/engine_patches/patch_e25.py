"""portal-mod engine patch E25: a physics joint taken apart from Lua - a door kicked off its hinges.

physics_joint:deactivate() removes the joint from the simulation (CPHJoint::Deactivate: the ODE joint destroyed), so the
two elements it held move apart: the leaf of a ph_door flies free once pushed. Lua could only drive or limit a joint.
A joint so deactivated has no ODE joint behind it: get_axis_angle on it read a null pointer, so it now answers 0 then
(the door scheme asks the angle when it closes the door), and set_max_force_and_velocity only stores the values.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E25"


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


patch("xrGame/PhysicsShellScript.cpp", [
    ("                  .def(\"is_breakable\", &CPhysicsJoint::isBreakable)];", "replace",
     "                  .def(\"is_breakable\", &CPhysicsJoint::isBreakable)\n"
     "                  .def(\"deactivate\", &CPhysicsJoint::Deactivate) // portal-mod E25: a door off its hinges\n"
     "                  .def(\"is_active\", &is_joint_active)];"),
    ("void CPhysicsJoint::script_register(lua_State* L)\n", "before",
     "static bool is_joint_active(CPhysicsJoint* j) { return j->bActive; } // portal-mod E25\n\n"),
])

patch("xrGame/PHJoint.cpp", [
    ("float CPHJoint::GetAxisAngle(int axis_num)\n{\n    float ret = dInfinity;\n", "replace",
     "float CPHJoint::GetAxisAngle(int axis_num)\n{\n    float ret = dInfinity;\n"
     "    if (!bActive || !m_joint) // portal-mod E25: a joint taken apart from Lua has no ODE joint\n"
     "        return 0.f;\n"),
])

"""portal-mod engine patch E51: two-wheelers on the engine's CCar (user, 2026-11-24: «ещё бы байк по-хорошему»; a junk
bike from the game's own parts first, tools/bike_ogf.py).

A CCar with two wheels in line falls over: nothing in it keeps a body upright. A car definition with a
[portal_mod_bike] section now gets, every physics step (CCar::PhDataUpdate -> PortalModBikeStep):
  - a roll torque on the body (about its own forward axis) that holds it at a target lean - PID: roll_kp per rad off the
    target, roll_kd per rad/s of roll rate, roll_ki per rad*s summed near the target (within roll_i_max N m) to trim a
    steady push out. The target is the lean the steering asks for, atan(v^2 tan(steer) / (wheelbase g)), within
    max_lean, smoothed (first taken from how it actually turned, v * yaw rate: the lean fed back into itself and swung
    it 24 -> -19 -> 37 deg at 13 m/s - lab run 1); standing still with no rider it is
    stand_lean (it leans on an unseen stand); with a rider and stopped, upright (his feet are down). With no rider past
    fall_lean it is left lying; with a rider a fallen one is lifted - the target never more than right_step ahead of the
    roll, so the torque stays bounded and it comes up over about a second;
  - the steering cut with speed: the steering wheels' stops at atan(wheelbase * lat_acc / v^2) while a steer key is
    held (full lock at walking pace, a few degrees at 13 m/s - as a real bike is steered), so a turn never asks the tyres
    for more than lat_acc;
  - a log line a second while ridden ("* E51 bike ...");
  - its chase camera (CarCameras.cpp, cam_2) keeps level and follows its heading only, from chase_pitch (0.3 rad) above
    the horizon: the stock car camera turns with the body (a lean tilted the whole view) and looks down at 45 deg, where
    from 4 m a bike was a speck under its rider (bike_junk_02).
And CCar::Use (E46's way out): a vehicle with no doors at all lets the rider out beside the seat (E46 needed a door on
one side - on a bike F did nothing); for a seat on the middle line (x = 0) the left side first (the stand's side).
xrGame/Car.h and Car.cpp; and level_changer.cpp: no level change from inside any vehicle (E50's
heli-only guard widened). The bike's model and definition: tools/bike_ogf.py, config/models/vehicles/pm_bike_junk.ltx.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E51"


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


H_MEMBERS = """
    // portal-mod E51: a two-wheeler ([portal_mod_bike] in the car definition): held upright and leaned into its turns
    bool m_pm_bike = false;
    float m_pm_bike_L = 1.4f, m_pm_bike_kp = 4000.f, m_pm_bike_kd = 450.f, m_pm_bike_max_lean = 0.75f;
    float m_pm_bike_stand = -0.09f, m_pm_bike_lat = 8.f, m_pm_bike_fall = 1.15f, m_pm_bike_step = 0.6f;
    float m_pm_bike_ki = 4000.f, m_pm_bike_i_max = 500.f;
    float m_pm_bike_target = 0.f, m_pm_bike_i = 0.f;
    u32 m_pm_bike_log = 0;
    void PortalModBikeStep(dReal step);
"""

INIT = """
    // portal-mod E51: a two-wheeler
    m_pm_bike = !!ini->section_exist("portal_mod_bike");
    if (m_pm_bike)
    {
        m_pm_bike_L = READ_IF_EXISTS(ini, r_float, "portal_mod_bike", "wheelbase", 1.4f);
        m_pm_bike_kp = READ_IF_EXISTS(ini, r_float, "portal_mod_bike", "roll_kp", 4000.f);
        m_pm_bike_kd = READ_IF_EXISTS(ini, r_float, "portal_mod_bike", "roll_kd", 450.f);
        m_pm_bike_max_lean = READ_IF_EXISTS(ini, r_float, "portal_mod_bike", "max_lean", 0.75f);
        m_pm_bike_stand = READ_IF_EXISTS(ini, r_float, "portal_mod_bike", "stand_lean", -0.09f);
        m_pm_bike_lat = READ_IF_EXISTS(ini, r_float, "portal_mod_bike", "lat_acc", 8.f);
        m_pm_bike_fall = READ_IF_EXISTS(ini, r_float, "portal_mod_bike", "fall_lean", 1.15f);
        m_pm_bike_step = READ_IF_EXISTS(ini, r_float, "portal_mod_bike", "right_step", 0.6f);
        m_pm_bike_ki = READ_IF_EXISTS(ini, r_float, "portal_mod_bike", "roll_ki", 4000.f);
        m_pm_bike_i_max = READ_IF_EXISTS(ini, r_float, "portal_mod_bike", "roll_i_max", 500.f);
        // its chase camera keeps level and looks along it (CarCameras.cpp): the stock one turns with the body - a lean
        // tilted the whole view - and looks down at 45 deg, where from 4 m a bike was a speck under its rider (bike_junk_02)
        camera[ectChase]->m_Flags.set(CCameraBase::flRelativeLink, FALSE);
        camera[ectChase]->pitch = READ_IF_EXISTS(ini, r_float, "portal_mod_bike", "chase_pitch", 0.3f);
        m_pm_bike_target = m_pm_bike_stand;
        Msg("* E51 %s is a two-wheeler (wheelbase %.2f, roll %.0f/%.0f, lean <= %.2f)", cName().c_str(), m_pm_bike_L,
            m_pm_bike_kp, m_pm_bike_kd, m_pm_bike_max_lean);
    }
"""

STEP_CALL = """
    if (m_pm_bike) // portal-mod E51
        PortalModBikeStep(step);
"""

STEP_FN = """// portal-mod E51: a two-wheeler's balance and steering, every physics step
void CCar::PortalModBikeStep(dReal step)
{
    IKinematics* K = smart_cast<IKinematics*>(Visual());
    if (!K)
        return;
    auto it = bone_map.find(K->LL_GetBoneRoot());
    if (it == bone_map.end() || !it->second.element)
        return;
    dBodyID body = it->second.element->get_body();
    if (!body || !dBodyIsEnabled(body))
        return;
    // ODE's rotation is row-major 3x4: column c is the body's own axis c in the world (i right, k forward)
    const dReal* R = dBodyGetRotation(body);
    Fvector i, j, k, w, v;
    i.set((float)R[0], (float)R[4], (float)R[8]);
    j.set((float)R[1], (float)R[5], (float)R[9]);
    k.set((float)R[2], (float)R[6], (float)R[10]);
    const dReal* W = dBodyGetAngularVel(body);
    const dReal* V = dBodyGetLinearVel(body);
    w.set((float)W[0], (float)W[1], (float)W[2]);
    v.set((float)V[0], (float)V[1], (float)V[2]);
    const float roll = asinf(_max(-1.f, _min(1.f, -i.y))); // > 0: leaning right
    const float roll_rate = -w.dotproduct(k); // > 0: rolling right (a positive turn about k lifts i)
    const float yaw = w.dotproduct(j); // about its own up (> 0: turning right): w.y on a slope had the roll rate in it
    const float fwd = v.dotproduct(k);
    const float steer = m_steering_wheels.empty() ? 0.f : m_steering_wheels.begin()->GetSteerAngle(); // < 0: steered right
    const bool rider = !!Owner();
    if (!rider && _abs(roll) > m_pm_bike_fall)
    {
        m_pm_bike_i = 0.f;
        return; // lying: let it be
    }
    float target;
    if (!rider && _abs(fwd) < 1.f)
        target = m_pm_bike_stand;
    else
    {
        // the lean the steering asks for: lateral acceleration v^2 tan(steer) / wheelbase. Open loop - a lean taken from
        // how it actually turned (speed x yaw rate) fed back into itself: lab run 1 swung 24 -> -19 -> 37 deg at 13 m/s
        // and spun under braking
        target = atanf(fwd * fwd * tanf(-steer) / (m_pm_bike_L * 9.81f));
        target = _max(-m_pm_bike_max_lean, _min(m_pm_bike_max_lean, target));
    }
    m_pm_bike_target += (target - m_pm_bike_target) * _min(1.f, (float)step * 8.f);
    // a fallen one is lifted: the target never more than right_step ahead of the roll
    const float t = _max(roll - m_pm_bike_step, _min(roll + m_pm_bike_step, m_pm_bike_target));
    // a steady push is trimmed out (riding straight it sat 3 deg right on ~200 N m): an integral, summed only near the
    // target so a turn's lag does not wind it up
    const float e = t - roll;
    if (_abs(e) < 0.1f)
        m_pm_bike_i = _max(-m_pm_bike_i_max, _min(m_pm_bike_i_max, m_pm_bike_i + m_pm_bike_ki * e * (float)step));
    const float torque = -m_pm_bike_kp * e + m_pm_bike_kd * roll_rate - m_pm_bike_i; // about k: positive leans it left
    dBodyAddTorque(body, k.x * torque, k.y * torque, k.z * torque);

    // the steering cut with speed while a steer key is held
    float lim = 0.f;
    if (e_state_steer != idle)
    {
        const float sp = _max(_abs(fwd), 0.1f);
        lim = atanf(m_pm_bike_L * m_pm_bike_lat / (sp * sp));
        for (auto& s : m_steering_wheels)
        {
            if ((e_state_steer == right) == (s.pos_right > 0.f))
                s.pwheel->SetSteerHiLimit(_min(s.hi_limit, lim));
            else
                s.pwheel->SetSteerLoLimit(_max(s.lo_limit, -lim));
        }
    }
    if (rider && Device.dwTimeGlobal > m_pm_bike_log)
    {
        m_pm_bike_log = Device.dwTimeGlobal + 1000;
        Msg("* E51 bike %s: roll %.1f target %.1f speed %.1f yaw %.2f steer %.1f lim %.1f torque %.0f (i %.0f)",
            cName().c_str(), rad2deg(roll), rad2deg(t), fwd, yaw, rad2deg(steer), rad2deg(lim), torque, m_pm_bike_i);
    }
}

"""

E46_SIDE_OLD = "        const float driver_side = m_sits_transforms.c.x < 0.f ? -1.f : 1.f;"
E46_SIDE_NEW = ("        // portal-mod E51: a seat on the middle line (a bike) gets out on the left, the stand's side\n"
                "        const float driver_side = m_sits_transforms.c.x <= 0.f ? -1.f : 1.f;")
E46_NODOOR_OLD = """            if (!door)
                continue;
            Fvector out_local, from_local, out_w, from_w, d;"""
E46_NODOOR_NEW = """            if (!door)
            {
                if (!m_doors.empty())
                    continue;
                mid.set(m_sits_transforms.c.x + side * 0.3f, 0.f, 0.f); // portal-mod E51: no doors at all (a bike): beside the seat
            }
            Fvector out_local, from_local, out_w, from_w, d;"""
E46_OPEN_OLD = """            if (door->state != SDoor::broken)
                door->Open();
            m_exit_position.set(out_w);"""
E46_OPEN_NEW = """            if (door && door->state != SDoor::broken) // portal-mod E51: door may be none
                door->Open();
            m_exit_position.set(out_w);"""


LC_TOUCH_OLD = "    if (smart_cast<CHelicopter*>(l_tpActor->Holder())) // portal-mod E50: no level change at a helicopter's controls\n"
LC_TOUCH_NEW = ("    // portal-mod E50: no level change at a helicopter's controls; portal-mod E51: nor in any vehicle (the car would stay behind on\n"
                "    // the old level with the player still holding it)\n"
                "    if (l_tpActor->Holder())\n")
LC_INVITE_OLD = "!(Actor() && smart_cast<CHelicopter*>(Actor()->Holder()))) // portal-mod E50"
LC_INVITE_NEW = "!(Actor() && Actor()->Holder())) // portal-mod E50, portal-mod E51: not from any vehicle"

CAM_CHASE_OLD = "    case ectChase: break;\n"
CAM_CHASE_NEW = """    case ectChase:
        if (m_pm_bike) // portal-mod E51: a bike's chase camera follows its heading only (no lean, no pitch)
        {
            Fvector xyz;
            XFORM().getXYZi(xyz);
            active_camera->yaw = xyz.y;
        }
        break;
"""


def main():
    patch("xrGame/Car.h", [("    float m_steer_angle;\n", "after", H_MEMBERS)])
    patch("xrGame/Car.cpp", [
        ("    m_steer_angle = 0.f;\n    // ref_wheel.Init();\n", "after", INIT),
        ("    m_steer_angle = m_steering_wheels.begin()->GetSteerAngle() * 0.1f + m_steer_angle * 0.9f;\n"
         "    VERIFY(_valid(m_steer_angle));\n", "after", STEP_CALL),
        ("BOOL CCar::UsedAI_Locations() { return (FALSE); }", "before", STEP_FN),
        (E46_SIDE_OLD, "replace", E46_SIDE_NEW),
        (E46_NODOOR_OLD, "replace", E46_NODOOR_NEW),
        (E46_OPEN_OLD, "replace", E46_OPEN_NEW),
    ])
    # the heli's E50 guards widened to any vehicle (heli session's OK, 2026-11-24)
    patch("xrGame/level_changer.cpp", [(LC_TOUCH_OLD, "replace", LC_TOUCH_NEW), (LC_INVITE_OLD, "replace", LC_INVITE_NEW)])
    patch("xrGame/CarCameras.cpp", [(CAM_CHASE_OLD, "replace", CAM_CHASE_NEW)])


if __name__ == "__main__":
    main()

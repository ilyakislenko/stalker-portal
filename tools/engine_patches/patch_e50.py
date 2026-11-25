"""portal-mod engine patch E50: the flyable Mi-24 (E44) made like a real one (user 2026-11-24, after the drone: «Да, весь
список» - the helicopter round 2).

  - The realistic flight (the default; V switches to E44's simple one and back): the mouse is the cyclic - it tilts the
    rotor's disc and the hull with it, the tilt holds where it is left (attitude hold); W/S tilt the nose too; jump /
    crouch move the collective (it stays where it is left; the accelerate key moves it faster); A/D are the pedals (the
    heading's rate, weaker with speed); at speed a bank turns it (a coordinated turn) and the tail follows the wind.
    Forces: the rotor's thrust (1.7 g at full collective) along the hull's up, gravity, drag in the hull's level frame
    (~70 m/s at 30 deg nose down, ~95 at the 43 deg limit, 10 m/s sideways; it climbs 12.5 m/s at full collective and
    sinks 16 at none); translational lift +12 % from 8 to 20 m/s. R held: hover hold (the cyclic against the drift, the
    collective against the climb; with jump / crouch it climbs / sinks at 3 m/s, slower near the ground). The cockpit
    view is the hull's (it rolls and pitches with it); behind, the camera follows the heading, level. The guns and the
    rockets aim along the hull (the boresight): the aim point is `pilot_aim()`.
  - Crashes (both modes): what the rays stop is an impact - the hull into something faster than 7 m/s, a landing
    faster than 4 m/s down take health; the rotor's disc meeting something (a tree, a wall) faster than 4 m/s, or
    anything over the hull in the rotor's height while climbing faster than 2 m/s, destroys it (DieHelicopter: the
    pilot is thrown out, it burns and falls). Damage is a fraction of the health it had when first flown.
  - Ammunition: 1470 rounds and 128 rockets (4 x UB-32) per helicopter, loaded when first flown; none left, nothing
    fires. Lua: pilot_rounds(), pilot_rockets(), set_pilot_ammo(rounds, rockets) (scripts rearm it).
  - Nobody at the controls: left in the air it flies on with the realistic model, its collective winding down - it
    falls; down on the ground it is parked. Left on the ground it is parked at once: the engine off, the AI does not
    move it nor shoot (`set_pilot_parked(false)` gives it back to the AI).
  - E44's simple mode eases down onto the ground (its descent slows to ~1 m/s near it) - a landing is no impact.
  - At the controls of a helicopter there is no saving (the console's save, quick save: a message instead) and no
    level change (a level changer's zone does nothing to a helicopter's pilot).
  - The use tip at a helicopter: the string `pm_heli_character_use` (the mod's string table) instead of the car's.
  - Lua: pilot_mode(), set_pilot_mode(0/1), pilot_on_ground(), pilot_agl() (metres from the wheels down),
    pilot_collective() (0..1), pilot_pitch() / pilot_bank() (deg, nose up / right bank positive), pilot_heading()
    (rad, the engine's: increasing turns left), pilot_stick_pitch() / pilot_stick_bank() (deg, the cyclic), pilot_velocity(),
    pilot_aim(), pilot_view() (0 behind, 1 the cockpit), pilot_assist() (R held), pilot_hull() (0..1),
    pilot_crash_age() (ms since the last crash damage), pilot_parked(), set_pilot_parked(bool).
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E50"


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


# ------------------------------------------------------------------------------------------------------- the header
patch("xrGame/helicopter.h", [
    ("""    void PilotEject();
""", "after", """    // portal-mod E50: the realistic flight, crashes, ammunition, parked / falling with nobody at the controls
    int portal_pilot_mode() const { return m_pilot_mode; }
    void portal_set_pilot_mode(int mode);
    int portal_pilot_rounds() const { return m_pilot_ammo; }
    int portal_pilot_rockets() const { return m_pilot_rkt; }
    void portal_set_pilot_ammo(int rounds, int rockets);
    bool portal_pilot_on_ground() const { return m_pilot_ground; }
    float portal_pilot_agl() const { return m_pilot_agl; }
    float portal_pilot_collective() const { return m_pilot_coll; }
    float portal_pilot_pitch();
    float portal_pilot_bank();
    float portal_pilot_heading() const { return m_body.currBodyHPB.x; }
    float portal_pilot_stick_pitch();
    float portal_pilot_stick_bank();
    Fvector portal_pilot_velocity() const;
    Fvector portal_pilot_aim() const;
    float portal_pilot_vel(int i) const { return i == 0 ? m_pilot_vel.x : i == 1 ? m_pilot_vel.y : m_pilot_vel.z; } // by component
    float portal_pilot_aim_at(int i) const { return i == 0 ? m_pilot_aim.x : i == 1 ? m_pilot_aim.y : m_pilot_aim.z; }
    int portal_pilot_view() const { return m_pilot_view; }
    bool portal_pilot_assist() const { return m_pilot_on && pilot_key(ePilotAssist); }
    float portal_pilot_hull() const;
    u32 portal_pilot_crash_age() const { return m_pilot_crash_time ? Device.dwTimeGlobal - m_pilot_crash_time : u32(-1); }
    bool portal_pilot_parked() const { return m_pilot_parked; }
    void portal_set_pilot_parked(bool on);
"""),
    ("""        ePilotRocket = 1 << 8,
""", "after", """        ePilotAssist = 1 << 9, // portal-mod E50: R held, hover hold
"""),
    ("""    u32 m_pilot_hold_time[9]{};""", "replace", """    u32 m_pilot_hold_time[10]{};"""),
    ("""    u16 m_pilot_seat_bone{u16(-1)};
""", "after", """    int m_pilot_mode{1};               // portal-mod E50: 1 the realistic flight, 0 E44's simple one
    float m_pilot_coll{};              // the collective, 0..1
    float m_pilot_tp{}, m_pilot_tb{};  // the cyclic: the pitch and the bank it holds the hull at (rad, the engine's)
    float m_pilot_yaw{};               // the heading's rate (rad/s)
    float m_pilot_agl{};               // metres from the wheels to the ground under them
    float m_pilot_chase_h{};           // the camera behind: its heading, easing after the hull's
    u32 m_pilot_chase_frame{};
    int m_pilot_ammo{-1}, m_pilot_rkt{-1}; // rounds, rockets (-1: not loaded yet)
    float m_pilot_hp_full{};           // the health it had when first flown: crash damage is a fraction of it
    bool m_pilot_ghost{};              // left in the air: it flies on with nobody at the controls (and falls)
    bool m_pilot_parked{};             // left on the ground: the engine off, the AI does not move it
    float m_pilot_rotor_cut{};         // this step: the move toward what the rotor's disc met (m)
    bool m_pilot_rotor_up{};           // this step: something over the hull in the rotor's height stopped a climb
    u32 m_pilot_crash_time{};
    Fvector m_pilot_seat_local{};      // the seat in the hull's frame as last read alive (dead, the bones follow the physics)
"""),
    ("""    void PilotCollide(Fvector& m);
""", "after", """    void PilotStepReal(float dt);                                  // portal-mod E50
    void PilotImpacts(const Fvector& m0, const Fvector& m, float dt); // portal-mod E50
    void PilotDamage(float dmg, LPCSTR why);                        // portal-mod E50
    float PilotGroundGap();                                         // portal-mod E50
    void cam_UpdateReal(float dt, float fov);                       // portal-mod E50
"""),
])

# ---------------------------------------------------------------------------------------------------- the flight
REAL = r"""
// ---------------------------------------------------------------------------------------------------------------------
// portal-mod E50: the realistic flight, crashes, ammunition, parked / falling with nobody at the controls

float CHelicopter::portal_pilot_pitch()
{
    portal_heli_signs();
    return rad2deg(m_body.currBodyHPB.y * s_portal_pitch_sign);
}

float CHelicopter::portal_pilot_bank()
{
    portal_heli_signs();
    return rad2deg(m_body.currBodyHPB.z * s_portal_bank_sign);
}

float CHelicopter::portal_pilot_stick_pitch()
{
    portal_heli_signs();
    return rad2deg(m_pilot_tp * s_portal_pitch_sign);
}

float CHelicopter::portal_pilot_stick_bank()
{
    portal_heli_signs();
    return rad2deg(m_pilot_tb * s_portal_bank_sign);
}

// (out of line, logged once a second: a script read inf from the inline ones in some runs while the flight's own log was right)
Fvector CHelicopter::portal_pilot_velocity() const { return m_pilot_vel; }

Fvector CHelicopter::portal_pilot_aim() const { return m_pilot_aim; }

float CHelicopter::portal_pilot_hull() const
{
    const float full = m_pilot_hp_full > 0.f ? m_pilot_hp_full : _max(1.f, GetfHealth());
    return clampr(GetfHealth() / full, 0.f, 1.f);
}

void CHelicopter::portal_set_pilot_ammo(int rounds, int rockets)
{
    m_pilot_ammo = rounds;
    m_pilot_rkt = rockets;
}

void CHelicopter::portal_set_pilot_mode(int mode)
{
    mode = mode ? 1 : 0;
    if (mode == m_pilot_mode)
        return;
    m_pilot_mode = mode;
    if (mode == 1)
    {
        m_pilot_tp = angle_normalize_signed(m_body.currBodyHPB.y); // (the AI leaves its angles past 2 pi at times)
        m_pilot_tb = angle_normalize_signed(m_body.currBodyHPB.z);
        m_pilot_yaw = 0.f;
        m_pilot_coll = m_pilot_ground ? 0.f : PORTAL_HOVER;
        m_pilot_chase_h = m_body.currBodyHPB.x;
    }
    else
    {
        m_pilot_cam_h = m_body.currBodyHPB.x;
        m_pilot_cam_p = -0.2f;
        m_pilot_turn = 0.f;
    }
    Msg("* E50 heli %s: flight mode %s", cName().c_str(), mode ? "realistic" : "simple");
}

void CHelicopter::portal_set_pilot_parked(bool on)
{
    if (m_pilot_on || state() == CHelicopter::eDead)
        return;
    m_pilot_ghost = false;
    m_pilot_parked = on;
    if (on)
    {
        MGunFireEnd();
        TurnEngineSound(false);
    }
    else
    {
        TurnEngineSound(true);
        m_movement.currP = XFORM().c;
        m_movement.currPathH = m_body.currBodyHPB.x;
        m_movement.currPathP = 0.f;
        m_movement.curLinearSpeed = 0.f;
        m_movement.curLinearAcc = 0.f;
        Fvector p = XFORM().c;
        m_movement.SetDestPosition(&p);
        m_stepRemains = 0.f;
    }
    Msg("* E50 heli %s: %s", cName().c_str(), on ? "parked (engine off, no AI)" : "given back to the AI");
}

// metres from the wheels down to what is under them (400: nothing within reach)
float CHelicopter::PilotGroundGap()
{
    Fvector p;
    XFORM().transform_tiny(p, Fvector{0.f, m_pilot_box.min.y + 0.5f, 0.f});
    const float r = PilotRay(p, Fvector{0.f, -1.f, 0.f}, 400.f);
    return r >= 0.f ? r - 0.5f : 400.f;
}

void CHelicopter::PilotDamage(float dmg, LPCSTR why)
{
    if (state() == CHelicopter::eDead)
        return;
    const float full = m_pilot_hp_full > 0.f ? m_pilot_hp_full : _max(1.f, GetfHealth());
    const float h0 = GetfHealth();
    SetfHealth(_max(0.f, h0 - dmg * full));
    m_pilot_crash_time = Device.dwTimeGlobal;
    Msg("* E50 heli %s: %s - damage %.2f of its health, %.2f -> %.2f (of %.2f)", cName().c_str(), why, dmg, h0, GetfHealth(), full);
    if (GetfHealth() <= 0.005f * full)
        DieHelicopter(); // the pilot thrown out (E44), it burns and falls
}

// what PilotCollide stopped this step, as speeds: the hull into something, the wheels into the ground, the rotor's disc
void CHelicopter::PilotImpacts(const Fvector& m0, const Fvector& m, float dt)
{
    if (dt <= 0.f || state() == CHelicopter::eDead)
        return;
    const float lx = _abs(m.x) < _abs(m0.x) - 1e-4f ? m_pilot_vel.x : 0.f;
    const float lz = _abs(m.z) < _abs(m0.z) - 1e-4f ? m_pilot_vel.z : 0.f;
    const float ly = (m.y > m0.y + 1e-4f || m.y < m0.y - 1e-4f) ? m_pilot_vel.y : 0.f;
    const float hull = _sqrt(lx * lx + lz * lz);
    const float down = ly < 0.f ? -ly : 0.f;
    const float rise = ly > 0.f ? ly : 0.f;
    const float rotor = m_pilot_rotor_cut / dt;
    string256 why;
    if (rotor > 4.f || (m_pilot_rotor_up && rise > 2.f))
    {
        xr_sprintf(why, "the rotor struck (%.1f m/s%s)", rotor, m_pilot_rotor_up ? ", from above" : "");
        PilotDamage(10.f, why);
        return;
    }
    float dmg = 0.f;
    if (rotor > 1.5f)
        dmg += 0.12f;
    if (hull > 7.f)
        dmg += (hull - 7.f) * (hull - 7.f) * 0.003f;
    if (down > 4.f)
        dmg += (down - 4.f) * (down - 4.f) * 0.02f;
    if (dmg > 0.f)
    {
        xr_sprintf(why, "an impact: the hull %.1f m/s, down %.1f m/s, the rotor %.1f m/s", hull, down, rotor);
        PilotDamage(dmg, why);
    }
}

void CHelicopter::PilotStepReal(float dt)
{
    portal_heli_signs();
    const bool ghost = !m_pilot_on;
    float& H = m_body.currBodyHPB.x;
    float& P = m_body.currBodyHPB.y;
    float& B = m_body.currBodyHPB.z;
    P = angle_normalize_signed(P); // the AI leaves its angles past 2 pi at times (a bank of 359 deg made a 60 deg stick)
    B = angle_normalize_signed(B);
    m_pilot_agl = PilotGroundGap();

    float in_c = 0.f, in_y = 0.f, in_p = 0.f;
    bool boost = false, assist = false;
    if (!ghost)
    {
        in_c = (pilot_key(ePilotUp) ? 1.f : 0.f) - (pilot_key(ePilotDown) ? 1.f : 0.f);
        in_y = (pilot_key(ePilotRight) ? 1.f : 0.f) - (pilot_key(ePilotLeft) ? 1.f : 0.f);
        in_p = (pilot_key(ePilotBack) ? 1.f : 0.f) - (pilot_key(ePilotFwd) ? 1.f : 0.f); // S lifts the nose, W dips it
        boost = pilot_key(ePilotBoost);
        assist = pilot_key(ePilotAssist);
    }
    Fvector f, r;
    f.set(-_sin(H), 0.f, _cos(H));
    r.set(_cos(H), 0.f, _sin(H));
    const float vf = m_pilot_vel.dotproduct(f), vs = m_pilot_vel.dotproduct(r), vy = m_pilot_vel.y;
    const float vh = _sqrt(vf * vf + vs * vs);

    // the collective (it stays where it is left); nobody at the controls: the engine winds down
    if (ghost)
        m_pilot_coll = _max(0.f, m_pilot_coll - 0.15f * dt);
    else
        m_pilot_coll += in_c * (boost ? 0.9f : 0.4f) * dt;
    // the cyclic from the keys
    m_pilot_tp += in_p * 0.7f * dt * s_portal_pitch_sign;
    if (assist)
    {
        // hover hold: tilted against the level drift, the collective against the climb (jump / crouch: 3 m/s up / down,
        // slower near the ground)
        const float wp = clampr(vf * 0.06f, -0.35f, 0.35f) * s_portal_pitch_sign;
        const float wb = clampr(-vs * 0.06f, -0.35f, 0.35f) * s_portal_bank_sign;
        m_pilot_tp += (wp - m_pilot_tp) * _min(1.f, dt * 2.5f);
        m_pilot_tb += (wb - m_pilot_tb) * _min(1.f, dt * 2.5f);
        const float want_vy = in_c * (in_c < 0.f ? _min(3.f, 0.6f + _max(0.f, m_pilot_agl) * 0.4f) : 3.f);
        const float tilt = _max(0.5f, _cos(P) * _cos(B));
        const float wc = PORTAL_HOVER / tilt - (vy - want_vy) * 0.08f;
        m_pilot_coll += clampr(wc - m_pilot_coll, -0.8f * dt, 0.8f * dt);
    }
    clamp(m_pilot_coll, 0.f, 1.f);
    {
        float up = m_pilot_tp * s_portal_pitch_sign;
        clamp(up, -0.75f, 0.5f); // 43 deg nose down, 29 up
        m_pilot_tp = up * s_portal_pitch_sign;
        clamp(m_pilot_tb, -1.05f, 1.05f); // 60 deg either side
    }
    // on its wheels under the hover's collective: it sits level, the stick centres, it does not turn
    const bool sitting = m_pilot_ground && m_pilot_coll < PORTAL_HOVER * 0.9f;
    if (sitting)
    {
        m_pilot_tp += (0.f - m_pilot_tp) * _min(1.f, dt * 3.f);
        m_pilot_tb += (0.f - m_pilot_tb) * _min(1.f, dt * 3.f);
    }
    // the hull follows the cyclic (57 deg/s in pitch, 80 in bank)
    P += clampr((sitting ? 0.f : m_pilot_tp) - P, -1.0f * dt, 1.0f * dt);
    B += clampr((sitting ? 0.f : m_pilot_tb) - B, -1.4f * dt, 1.4f * dt);

    // the heading: the pedals (weaker with speed), at speed the bank's coordinated turn; the tail into the wind
    const float s = clampr((vh - 8.f) / 14.f, 0.f, 1.f);
    float want = -in_y * (0.9f - 0.55f * s);
    if (vh > 8.f)
        want -= PORTAL_G * tanf(clampr(B * s_portal_bank_sign, -1.2f, 1.2f)) / _max(vh, 10.f) * s;
    if (sitting)
        want = 0.f;
    m_pilot_yaw += clampr(want - m_pilot_yaw, -2.f * dt, 2.f * dt);
    H = angle_normalize_signed(H + m_pilot_yaw * dt);
    if (vh > 15.f && !sitting)
    {
        const float hv = atan2f(-m_pilot_vel.x, m_pilot_vel.z);
        const float d = angle_difference_signed(hv, H);
        if (_abs(d) < 1.6f)
            H = angle_normalize_signed(H + d * 0.3f * s * dt);
    }

    // the forces: the thrust along the hull's up (+ translational lift), gravity, drag in the hull's level frame
    Fmatrix M;
    M.setHPB(H, P, B);
    const float T = m_pilot_coll * PORTAL_TMAX * (1.f + 0.12f * clampr((vh - 8.f) / 12.f, 0.f, 1.f));
    Fvector a;
    a.mul(M.j, T);
    a.y -= PORTAL_G;
    f.set(-_sin(H), 0.f, _cos(H));
    r.set(_cos(H), 0.f, _sin(H));
    const float vf2 = m_pilot_vel.dotproduct(f), vs2 = m_pilot_vel.dotproduct(r);
    a.mad(f, -(0.04f * vf2 + 0.0006f * vf2 * _abs(vf2)));
    a.mad(r, -(0.25f * vs2 + 0.01f * vs2 * _abs(vs2)));
    a.y -= 0.35f * vy + 0.015f * vy * _abs(vy);
    m_pilot_vel.mad(a, dt);
    if (m_pilot_ground) // the wheels: it rolls a little, it does not slide
    {
        const float k = _max(0.f, 1.f - (sitting ? 6.f : 1.5f) * dt);
        m_pilot_vel.x *= k;
        m_pilot_vel.z *= k;
    }

    // the move, cut by the rays; what they stop is an impact
    Fvector m;
    m.mul(m_pilot_vel, dt);
    const Fvector m0 = m;
    PilotCollide(m);
    PilotImpacts(m0, m, dt);
    if (state() == CHelicopter::eDead)
        return;
    if (_abs(m.x) < _abs(m0.x) - 1e-4f)
        m_pilot_vel.x = 0.f;
    if (_abs(m.z) < _abs(m0.z) - 1e-4f)
        m_pilot_vel.z = 0.f;
    if (m.y > m0.y + 1e-4f || m.y < m0.y - 1e-4f)
        m_pilot_vel.y = 0.f;

    Fvector pos;
    pos.add(XFORM().c, m);
    XFORM().setHPB(H, P, B);
    XFORM().translate_over(pos);
    m_movement.currP = pos;
    m_movement.currPathH = H;
    m_movement.currPathP = 0.f;
    m_movement.curLinearSpeed = m_pilot_vel.magnitude();

    if (ghost && m_pilot_ground && m_pilot_vel.magnitude() < 0.5f)
    {
        m_pilot_ghost = false;
        m_pilot_parked = true;
        TurnEngineSound(false);
        Msg("* E50 heli %s: down with nobody at the controls at (%.1f, %.1f, %.1f), health %.2f - parked", cName().c_str(), pos.x, pos.y, pos.z, GetfHealth());
    }
    if (Device.dwTimeGlobal >= m_pilot_log_time)
    {
        m_pilot_log_time = Device.dwTimeGlobal + 1000;
        Msg("* E50 heli %s%s at (%.1f, %.1f, %.1f) v (%.1f, %.1f, %.1f) %.1f m/s, agl %.1f, heading %.0f, pitch %.0f, bank %.0f (stick %.0f/%.0f), collective %.2f, yaw %.0f deg/s, %s%s, keys %03x, %d rounds, %d rockets, hull %.2f",
            cName().c_str(), ghost ? " (nobody at the controls)" : "", pos.x, pos.y, pos.z, m_pilot_vel.x, m_pilot_vel.y, m_pilot_vel.z, m_pilot_vel.magnitude(), m_pilot_agl,
            rad2deg(H), rad2deg(P * s_portal_pitch_sign), rad2deg(B * s_portal_bank_sign), rad2deg(m_pilot_tp * s_portal_pitch_sign), rad2deg(m_pilot_tb * s_portal_bank_sign),
            m_pilot_coll, rad2deg(m_pilot_yaw), m_pilot_ground ? "on the ground" : "flying", assist ? ", hover hold" : "", m_pilot_keys | m_pilot_hold_keys, m_pilot_ammo,
            m_pilot_rkt, portal_pilot_hull());
    }
}

// the realistic flight's view: the cockpit is the hull's (it rolls and pitches with it); behind, the camera follows the
// heading, a little down, level. The guns' aim: along the hull from its nose (the boresight)
void CHelicopter::cam_UpdateReal(float dt, float fov)
{
    Fmatrix M;
    M.setHPB(m_body.currBodyHPB.x, m_body.currBodyHPB.y, m_body.currBodyHPB.z);
    Fvector dir, up, P;
    if (m_pilot_view == 1)
    {
        dir = M.k;
        up = M.j;
        P = PilotSeat();
        P.mad(M.j, 0.75f);
    }
    else
    {
        if (Device.dwFrame != m_pilot_chase_frame)
        {
            m_pilot_chase_frame = Device.dwFrame;
            m_pilot_chase_h = angle_normalize_signed(m_pilot_chase_h + angle_difference_signed(m_body.currBodyHPB.x, m_pilot_chase_h) * _min(1.f, dt * 2.5f));
        }
        Fmatrix V;
        V.setHPB(m_pilot_chase_h, -0.2f, 0.f);
        dir = V.k;
        up = V.j;
        Fvector pivot = XFORM().c;
        pivot.y += _max(2.f, m_pilot_box.max.y + 1.5f);
        const float want = 1.2f * _max(m_pilot_box.max.z - m_pilot_box.min.z, 8.f);
        Fvector back;
        back.invert(dir);
        const float rr = PilotRay(pivot, back, want + 0.5f);
        const float d = rr >= 0.f ? _max(1.f, rr - 0.5f) : want;
        if (Device.dwFrame != m_pilot_cam_frame)
        {
            m_pilot_cam_frame = Device.dwFrame;
            if (m_pilot_cam_d <= 0.f || d < m_pilot_cam_d)
                m_pilot_cam_d = d;
            else
                m_pilot_cam_d += (d - m_pilot_cam_d) * _min(1.f, dt * 2.f);
        }
        P.mad(pivot, back, _min(m_pilot_cam_d, d));
    }
    dir.getHP(m_pilot_cam_h, m_pilot_cam_p);
    m_pilot_cam->vPosition.set(P);
    m_pilot_cam->vDirection.set(dir);
    m_pilot_cam->vNormal.set(up);
    m_pilot_cam->yaw = -m_pilot_cam_h;
    m_pilot_cam->pitch = -m_pilot_cam_p;
    m_pilot_cam->roll = 0.f;
    m_pilot_cam->f_fov = fov;

    Fvector A;
    A.mad(XFORM().c, M.k, m_pilot_box.max.z + 1.f);
    const float ar = PilotRay(A, M.k, 1500.f);
    m_pilot_aim.mad(A, M.k, ar >= 0.f ? ar : 1500.f);

    Level().Cameras().UpdateFromCamera(m_pilot_cam);
}
"""

patch("xrGame/Helicopter.cpp", [
    ("""Fvector CHelicopter::PilotSeat()
{
    Fvector p;
    if (m_pilot_seat_bone != u16(-1))
    {
        IKinematics* K = smart_cast<IKinematics*>(Visual());
        XFORM().transform_tiny(p, K->LL_GetTransform(m_pilot_seat_bone).c);
    }
    else
        XFORM().transform_tiny(p, Fvector{0.f, 0.f, m_pilot_box.max.z * 0.5f});
    return p;
}
""", "replace", """Fvector CHelicopter::PilotSeat()
{
    // portal-mod E50: once it is dead its bones follow the physics shell's elements and the seat's bone read near the
    // level's origin (the pilot thrown out 70 m off the wreck) - the seat as last read alive, in the hull's frame
    if (m_pilot_seat_bone == u16(-1))
        m_pilot_seat_local.set(0.f, 0.f, m_pilot_box.max.z * 0.5f);
    else if (state() != CHelicopter::eDead)
        m_pilot_seat_local = smart_cast<IKinematics*>(Visual())->LL_GetTransform(m_pilot_seat_bone).c;
    Fvector p;
    XFORM().transform_tiny(p, m_pilot_seat_local);
    return p;
}
"""),
    # the simple flight's step (E44): the hull's angles normalized
    ("""    float& B = m_body.currBodyHPB.z;
""", "after",
     """    P = angle_normalize_signed(P); // portal-mod E50: the AI leaves its angles past 2 pi at times
    B = angle_normalize_signed(B);
"""),
    # the rotor's radius: a constant (the visual's box follows the blades' animation)
    ("""    m_pilot_rotor_r = _max(_abs(vb.min.x), _abs(vb.max.x)) * 0.85f;""", "replace",
     """    m_pilot_rotor_r = READ_IF_EXISTS(pSettings, r_float, *cNameSect(), "pilot_rotor_radius", 8.6f); // portal-mod E50: the Mi-24's 17.3 m disc (the visual's box follows the blades: 8.4..10.4)"""),
    # the pilot's rays: passable materials (bushes) are no obstacle
    ("""#include "CustomRocket.h"
""", "replace",
     """#include "CustomRocket.h"
#include "../xr_3da/GameMtlLib.h" // portal-mod E50: passable materials are no obstacle
"""),
    ("""    collide::rq_results R;
    collide::ray_defs RD(from, dir, range, CDB::OPT_ONLYNEAREST | CDB::OPT_CULL, collide::rqtBoth);
    if (Level().ObjectSpace.RayQuery(R, RD, nullptr, this, portal_heli_ray_test, this) && R.r_count())
        return R.r_begin()->range;
    return -1.f;
}
""", "replace",
     """    collide::rq_results R;
    collide::ray_defs RD(from, dir, range, CDB::OPT_CULL, collide::rqtBoth);
    float best = -1.f;
    if (Level().ObjectSpace.RayQuery(R, RD, nullptr, this, portal_heli_ray_test, this))
    {
        // portal-mod E50: what a body passes through (bushes and the like: flPassable) is no obstacle - the nearest of the rest
        for (const collide::rq_result* r = R.r_begin(); r != R.r_end(); ++r)
        {
            if (!r->O)
            {
                const CDB::TRI* T = Level().ObjectSpace.GetStaticTris() + r->element;
                if (GMLib.GetMaterialByIdx(T->material)->Flags.is(SGameMtl::flPassable))
                    continue;
            }
            if (best < 0.f || r->range < best)
                best = r->range;
        }
    }
    return best;
}
"""),
    # a script-spawned helicopter (the call radio): no "$editor" cycle, no engine sound
    ("""    IKinematicsAnimated* A = smart_cast<IKinematicsAnimated*>(Visual());
    if (A)
    {
        A->PlayCycle(*heli->startup_animation);
        K->CalculateBones(TRUE);
    }

    m_engineSound.create(*heli->engine_sound, st_Effect, sg_SourceType);
    m_engineSound.play_at_pos(0, XFORM().c, sm_Looped);
""", "replace",
     """    IKinematicsAnimated* A = smart_cast<IKinematicsAnimated*>(Visual());
    if (A)
    {
        // portal-mod E50: a script-spawned helicopter (the call radio) has "$editor" for its cycle - "idle" then
        MotionID m = A->ID_Cycle_Safe(heli->startup_animation);
        if (!m.valid())
            m = A->ID_Cycle_Safe(shared_str("idle"));
        if (m.valid())
            A->PlayCycle(m);
        K->CalculateBones(TRUE);
    }

    {
        // portal-mod E50: ... and no engine sound - the section's engine_sound or the vanilla one
        shared_str snd = heli->engine_sound;
        if (!snd.size())
            snd = READ_IF_EXISTS(pSettings, r_string, cNameSect(), "engine_sound", "alexmx\\\\helicopter");
        string_path fn;
        if (snd.size() && FS.exist(fn, "$game_sounds$", *snd, ".ogg"))
        {
            m_engineSound.create(*snd, st_Effect, sg_SourceType);
            m_engineSound.play_at_pos(0, XFORM().c, sm_Looped);
        }
        else
            Msg("~ portal-mod E50: [%s] has no engine sound [%s]", cName().c_str(), snd.c_str());
    }
"""),
    ("""    if (m_pilot_on) // portal-mod E44: a player flies it - the AI's movement is off
        PilotStep(Device.fTimeDelta);
    else
    {
        m_movement.Update();""", "replace",
     """    if (m_pilot_on || m_pilot_ghost) // portal-mod E44: a player flies it - the AI's movement is off (E50: or nobody, falling)
        PilotStep(Device.fTimeDelta);
    else if (!m_pilot_parked) // portal-mod E50: left on the ground, the AI does not move it
    {
        m_movement.Update();"""),
    ("""        PilotWeapons();
    else
    {
        m_enemy.Update();""", "replace",
     """        PilotWeapons();
    else if (!m_pilot_parked && !m_pilot_ghost) // portal-mod E50: left or falling: nobody shoots
    {
        m_enemy.Update();"""),
    ("""float CHelicopter::PilotRay(const Fvector& from, const Fvector& dir, float range)
{""", "before", """// portal-mod E50: the realistic flight's numbers
static constexpr float PORTAL_G = 9.81f;
static constexpr float PORTAL_TMAX = 1.7f * PORTAL_G; // the rotor's thrust at full collective (per kg)
static constexpr float PORTAL_HOVER = PORTAL_G / PORTAL_TMAX;

// portal-mod E50: which way the engine's pitch and bank go (+P lifts the nose, +B tips the thrust right), found once
static float s_portal_pitch_sign = 0.f, s_portal_bank_sign = 0.f;
static void portal_heli_signs()
{
    if (s_portal_pitch_sign != 0.f)
        return;
    Fmatrix M;
    M.setHPB(0.f, 0.3f, 0.f);
    s_portal_pitch_sign = M.k.y > 0.f ? 1.f : -1.f;
    M.setHPB(0.f, 0.f, 0.3f);
    s_portal_bank_sign = M.j.x > 0.f ? 1.f : -1.f; // heading 0: the right is +x
    Msg("* E50 heli signs: pitch %+.0f, bank %+.0f", s_portal_pitch_sign, s_portal_bank_sign);
}

"""),
    ("""    case kWPN_ZOOM: return 8;
""", "after", """    case kWPN_RELOAD: return 9; // portal-mod E50: hover hold
"""),
    ("""    for (int i = 0; i < 9; ++i)""", "replace", """    for (int i = 0; i < 10; ++i)"""),
    ("""        Msg("* E44 heli %s: view %s (cam key %d)", cName().c_str(), m_pilot_view ? "the cockpit" : "behind", int(cmd - kCAM_1) + 1);
    }
""", "after", """    else if (cmd == kWPN_FUNC) // portal-mod E50: V - the flight mode
        portal_set_pilot_mode(1 - m_pilot_mode);
"""),
    ("""    const float scale = psMouseSens * psMouseSensScale / 50.f;
""", "after", """    if (m_pilot_mode == 1) // portal-mod E50: the mouse is the cyclic (drawn back: the nose up; to the right: bank right)
    {
        portal_heli_signs();
        const float k = scale * 0.6f;
        m_pilot_tb += float(dx) * k * s_portal_bank_sign;
        m_pilot_tp += (psMouseInvert.test(1) ? -1.f : 1.f) * float(dy) * k * s_portal_pitch_sign;
        return;
    }
"""),
    ("""    m_pilot_vel.setHP(m_movement.currPathH, m_movement.currPathP).mul(m_movement.curLinearSpeed);""", "replace",
     """    if (!m_pilot_ghost) // portal-mod E50: back at the controls of a falling one: its own velocity
        m_pilot_vel.setHP(m_movement.currPathH, m_movement.currPathP).mul(m_movement.curLinearSpeed);"""),
    ("""    m_pilot_ground = false;
    MGunFireEnd();
""", "after", """    // portal-mod E50: the realistic flight from the hull's attitude; on the ground the collective down, in the air the
    // hover's; the ammunition loaded the first time
    portal_heli_signs();
    m_pilot_ghost = false;
    m_pilot_parked = false;
    m_pilot_tp = angle_normalize_signed(m_body.currBodyHPB.y); // (the AI leaves its angles past 2 pi at times)
    m_pilot_tb = angle_normalize_signed(m_body.currBodyHPB.z);
    m_pilot_yaw = 0.f;
    m_pilot_agl = PilotGroundGap();
    m_pilot_coll = m_pilot_agl < 0.6f ? 0.f : PORTAL_HOVER;
    m_pilot_chase_h = m_body.currBodyHPB.x;
    if (m_pilot_hp_full <= 0.f)
        m_pilot_hp_full = _max(1.f, GetfHealth());
    if (m_pilot_ammo < 0)
        m_pilot_ammo = 1470;
    if (m_pilot_rkt < 0)
        m_pilot_rkt = 128;
"""),
    ("""    CHolderCustom::detach_Actor();
    m_pilot_on = false;
""", "after", """    // portal-mod E50: left in the air it flies on with nobody at the controls (its collective winding down: it falls);
    // left on the ground it is parked - the engine off, the AI does not move it
    const bool air = !m_pilot_ground && !m_pilot_eject && state() != CHelicopter::eDead;
    m_pilot_ghost = air;
    m_pilot_parked = !air && state() != CHelicopter::eDead;
    if (air)
    {
        if (m_pilot_mode == 0)
        {
            m_pilot_tp = angle_normalize_signed(m_body.currBodyHPB.y); // (the AI leaves its angles past 2 pi at times)
            m_pilot_tb = angle_normalize_signed(m_body.currBodyHPB.z);
        }
        m_pilot_coll = m_pilot_mode == 0 ? PORTAL_HOVER : _min(m_pilot_coll, PORTAL_HOVER);
        Msg("* E50 heli %s: left in the air (%.1f m up) - nobody at the controls", cName().c_str(), m_pilot_agl);
    }
    else if (m_pilot_parked)
        TurnEngineSound(false);
"""),
    ("""    const Fbox& b = m_pilot_box;
""", "after", """    m_pilot_rotor_cut = 0.f; // portal-mod E50
    m_pilot_rotor_up = false;
"""),
    ("""            if (r >= 0.f)
                m.y = _max(0.f, _min(m.y, r - top - 0.3f));""", "replace",
     """            if (r >= 0.f)
            {
                const float y0 = m.y;
                m.y = _max(0.f, _min(m.y, r - top - 0.3f));
                if (m.y < y0 - 1e-3f)
                    m_pilot_rotor_up = true; // portal-mod E50: something over the hull, in the rotor's height
            }"""),
    ("""            const float r = PilotRay(p, d, allow + m_pilot_rotor_r);
            if (r >= 0.f)
                allow = _max(0.f, _min(allow, r - m_pilot_rotor_r));""", "replace",
     """            const float r = PilotRay(p, d, allow + m_pilot_rotor_r);
            if (r >= 0.f)
            {
                const float a0 = allow;
                allow = _max(0.f, _min(allow, r - m_pilot_rotor_r));
                if (allow < a0 - 1e-4f) // portal-mod E50: the rotor's disc met something, at the speed it went that way
                    m_pilot_rotor_cut = _sqrt(m_pilot_rotor_cut * m_pilot_rotor_cut + c * c);
            }"""),
    ("""        m_pilot_keys = m_pilot_hold_keys = 0;
""", "after", """    if (m_pilot_mode == 1 || !m_pilot_on) // portal-mod E50: the realistic flight (and nobody at the controls)
    {
        PilotStepReal(dt);
        return;
    }
"""),
    ("""    const float wy = in_u * (in_u > 0.f ? 9.f : 11.f);""", "replace",
     """    m_pilot_agl = PilotGroundGap(); // portal-mod E50: down it eases onto the ground (~1 m/s near it): no hard landing
    const float wy = in_u > 0.f ? in_u * 9.f : in_u * _min(11.f, 1.f + _max(0.f, m_pilot_agl) * 0.6f);"""),
    ("""    PilotCollide(m);
    if (_abs(m.x) < _abs(m0.x) - 1e-4f)""", "replace",
     """    PilotCollide(m);
    PilotImpacts(m0, m, dt); // portal-mod E50: what the rays stopped is an impact
    if (state() == CHelicopter::eDead)
        return;
    if (_abs(m.x) < _abs(m0.x) - 1e-4f)"""),
    ("""    if (pilot_key(ePilotFire))
    {""", "replace", """    if (pilot_key(ePilotFire) && m_pilot_ammo != 0) // portal-mod E50: while the rounds last
    {"""),
    ("""    if (pilot_key(ePilotRocket) && Device.dwTimeGlobal - m_last_rocket_attack > 400)""", "replace",
     """    if (pilot_key(ePilotRocket) && m_pilot_rkt != 0 && Device.dwTimeGlobal - m_last_rocket_attack > 400) // portal-mod E50: while rockets last"""),
    ("""    if (!m_pilot_cam)
        return;
    Fmatrix V;""", "replace", """    if (!m_pilot_cam)
        return;
    if (m_pilot_mode == 1) // portal-mod E50: the realistic flight's view
    {
        cam_UpdateReal(dt, fov);
        return;
    }
    Fmatrix V;"""),
    ("""void CHelicopter::UpdateEx(float fov)
{""", "before", REAL.lstrip("\n") + "\n"),
])

patch("xrGame/HelicopterWeapon.cpp", [
    ("""void CHelicopter::OnShot()
{
""", "after", """    if (m_pilot_on && m_pilot_ammo == 0) // portal-mod E50: the belt is empty
    {
        MGunFireEnd();
        return;
    }
"""),
    ("""    if (m_pilot_on)
        ++m_pilot_shots; // portal-mod E44""", "replace", """    if (m_pilot_on)
    {
        ++m_pilot_shots; // portal-mod E44
        if (m_pilot_ammo > 0)
            --m_pilot_ammo; // portal-mod E50
    }"""),
    ("""            ++m_pilot_rockets;
""", "after", """            if (m_pilot_rkt > 0)
                --m_pilot_rkt; // portal-mod E50
"""),
])

patch("xrGame/helicopter_script.cpp", [
    ("""                  .def("pilot_gear", &CHelicopter::portal_pilot_gear)
""", "after", """                  .def("pilot_mode", &CHelicopter::portal_pilot_mode) // portal-mod E50
                  .def("set_pilot_mode", &CHelicopter::portal_set_pilot_mode)
                  .def("pilot_rounds", &CHelicopter::portal_pilot_rounds)
                  .def("pilot_rockets", &CHelicopter::portal_pilot_rockets)
                  .def("set_pilot_ammo", &CHelicopter::portal_set_pilot_ammo)
                  .def("pilot_on_ground", &CHelicopter::portal_pilot_on_ground)
                  .def("pilot_agl", &CHelicopter::portal_pilot_agl)
                  .def("pilot_collective", &CHelicopter::portal_pilot_collective)
                  .def("pilot_pitch", &CHelicopter::portal_pilot_pitch)
                  .def("pilot_bank", &CHelicopter::portal_pilot_bank)
                  .def("pilot_heading", &CHelicopter::portal_pilot_heading)
                  .def("pilot_stick_pitch", &CHelicopter::portal_pilot_stick_pitch)
                  .def("pilot_stick_bank", &CHelicopter::portal_pilot_stick_bank)
                  .def("pilot_velocity", &CHelicopter::portal_pilot_velocity)
                  .def("pilot_aim", &CHelicopter::portal_pilot_aim)
                  .def("pilot_vel", &CHelicopter::portal_pilot_vel)
                  .def("pilot_aim_at", &CHelicopter::portal_pilot_aim_at)
                  .def("pilot_view", &CHelicopter::portal_pilot_view)
                  .def("pilot_assist", &CHelicopter::portal_pilot_assist)
                  .def("pilot_hull", &CHelicopter::portal_pilot_hull)
                  .def("pilot_crash_age", &CHelicopter::portal_pilot_crash_age)
                  .def("pilot_parked", &CHelicopter::portal_pilot_parked)
                  .def("set_pilot_parked", &CHelicopter::portal_set_pilot_parked)
"""),
])

patch("xrGame/Actor.cpp", [
    ("""        else if (m_pVehicleWeLookingAt)
        {
            m_sDefaultObjAction = m_sCarCharacterUseAction;""", "replace",
     """        else if (m_pVehicleWeLookingAt)
        {
            // portal-mod E50: a helicopter has its own tip (the mod's string table)
            m_sDefaultObjAction = smart_cast<CHelicopter*>(RQ.O) ? "pm_heli_character_use" : m_sCarCharacterUseAction;"""),
])

patch("xrGame/level_changer.cpp", [
    ("""#include "level_changer.h"
""", "after", """#include "helicopter.h" // portal-mod E50
"""),
    ("""    if (!l_tpActor->g_Alive())
        return;
""", "after", """    if (smart_cast<CHelicopter*>(l_tpActor->Holder())) // portal-mod E50: no level change at a helicopter's controls
        return;
"""),
    ("""        if (m_entrance_time + 5.0f < Device.fTimeGlobal)""", "replace",
     """        if (m_entrance_time + 5.0f < Device.fTimeGlobal && !(Actor() && smart_cast<CHelicopter*>(Actor()->Holder()))) // portal-mod E50"""),
])

patch("xrGame/console_commands.cpp", [
    ("""            Msg("cannot make saved game because actor is dead :(");
            return;
        }
""", "after", """        if (smart_cast<CHelicopter*>(Actor()->Holder())) // portal-mod E50: no saving at a helicopter's controls
        {
            Msg("! cannot make a saved game: the actor flies a helicopter");
            SDrawStaticStruct* _s = HUD().GetUI()->UIGame()->AddCustomStatic("game_saved", true);
            _s->m_endTime = Device.fTimeGlobal + 3.0f;
            _s->wnd()->SetText(*CStringTable().translate("pm_heli_no_save"));
            return;
        }
"""),
    ("""#include "string_table.h"
""", "after", """#include "helicopter.h" // portal-mod E50
"""),
])

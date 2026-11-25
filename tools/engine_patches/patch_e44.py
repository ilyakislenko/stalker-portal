"""portal-mod engine patch E44: a Mi-24 the player flies (user 2026-11-24, Wild Territory concepts: "can we fly a
helicopter and shoot its machine gun and rockets? so that you can get into them").

In OGSR only CCar, CWeaponStatMgun and CWeaponMounted are CHolderCustom (things the actor sits in); CHelicopter is now one
too. F at its hull (within the take distance, like a car) gets in, F gets out beside the cockpit (the left side, else the
right, else on top) with the helicopter's velocity - in the air the player falls.
Flying (the AI's movement manager is off while seated; its flight is inertial like a plane's - a powered dive takes 10+ s
- so the player moves the helicopter by its XFORM on a simple hover model of its own):
  - WASD: forward / back and the roll (sideways); jump / crouch: up / down; the accelerate key: faster forward;
  - the mouse turns the view; the helicopter's heading follows the view's (rate-limited), the nose dips with the speed
    and the acceleration, it banks into strafes and turns; on its wheels it does not turn or slide (lift off first);
  - fire: the nose gun (YakB), zoom: rockets, left and right in turn; both at the point the view looks at (the view's ray
    from abreast of the helicopter on); out of the turret's reach the rounds go where the barrel points;
  - camera keys: 1 the cockpit, 2/3 behind (the default: 1.2 fuselage lengths behind and above, pulled in by walls).
An alive helicopter's physics shell collides with nothing, so rays (rqtBoth: rqtStatic misses pipes and physics
objects; the helicopter itself, the pilot, loose items and rockets skipped) from its fuselage's points stop the move per
world axis (it slides along what stops it): down from 0.5 m above the wheels (the ground may come no nearer - it lands on
its wheels), up from the middle to the rotor's height, sideways from the nose, tail, middle and wing tips, and from the
rotor's hub as far as 0.85 of the rotor's radius. The fuselage's box is the visual's (the wings' span capped at 3.2 m).
The pilot is not drawn (the model has its own pilots) and sits at the `pilot2` bone (helicopter section's
`pilot_seat_bone`); its weapon is put away (as in a car). The actor's vehicle callbacks (on_attach_vehicle /
on_detach_vehicle) fire with the helicopter. A helicopter that dies with the player in it throws him out.
Lua: level.send_event_mouse_move(dx, dy) (a mouse move as the player's - the lab flies with it), helicopter:piloted(),
helicopter:pilot_gear() (metres from its origin down to its lowest point). A line a second in the log while flown
("* E44 heli ...").
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E44"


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


patch("xrGame/helicopter.h", [
    ('#include "Explosive.h"\n', "after", '#include "holder_custom.h" // portal-mod E44\n'),
    ("""                    public CExplosive
#ifdef DEBUG""", "replace", """                    public CExplosive,
                    public CHolderCustom // portal-mod E44: a player flies it
#ifdef DEBUG"""),
    ("""    virtual float GetHotness() override { return 0.f; }
""", "after", """
    // portal-mod E44: a player flies it (F in, F out): WASD forward/back and the roll, jump/crouch up/down, the mouse
    // turns the view (the heading follows it), fire the nose gun, zoom rockets; while flown the AI's movement is off,
    // the helicopter moves by its XFORM and rays keep it out of the ground and the walls
    virtual CHolderCustom* cast_holder_custom() override { return this; }
    virtual void OnMouseMove(int x, int y) override;
    virtual void OnKeyboardPress(int dik) override;
    virtual void OnKeyboardRelease(int dik) override;
    virtual void OnKeyboardHold(int dik) override;
    virtual CInventory* GetInventory() override { return nullptr; }
    virtual void cam_Update(float dt, float fov = 90.0f) override;
    virtual void UpdateEx(float fov) override;
    virtual bool Use(const Fvector& pos, const Fvector& dir, const Fvector& foot_pos) override;
    virtual bool attach_Actor(CGameObject* actor) override;
    virtual void detach_Actor() override;
    virtual bool allowWeapon() const override { return false; }
    virtual bool HUDView() const override { return true; }
    virtual Fvector ExitPosition() override;
    virtual Fvector ExitVelocity() override { return m_pilot_vel; }
    virtual CCameraBase* Camera() override { return m_pilot_cam; }
    bool portal_piloted() const { return m_pilot_on; }
    float portal_pilot_gear();
    void PilotEject();

private:
    enum
    {
        ePilotFwd = 1 << 0,
        ePilotBack = 1 << 1,
        ePilotLeft = 1 << 2,
        ePilotRight = 1 << 3,
        ePilotUp = 1 << 4,
        ePilotDown = 1 << 5,
        ePilotBoost = 1 << 6,
        ePilotFire = 1 << 7,
        ePilotRocket = 1 << 8,
    };
    CCameraBase* m_pilot_cam{};
    bool m_pilot_on{};
    u32 m_pilot_keys{};      // pressed (press / release)
    u32 m_pilot_hold_keys{}; // held (hold events, each good for 150 ms)
    u32 m_pilot_hold_time[9]{};
    Fvector m_pilot_vel{};
    float m_pilot_turn{}; // the heading's rate, rad/s
    float m_pilot_vfwd_prev{};
    float m_pilot_afwd{}; // the forward acceleration, smoothed (the nose's pitch)
    float m_pilot_cam_h{}, m_pilot_cam_p{}; // the view's world heading and pitch (Fvector::setHP)
    float m_pilot_cam_d{}; // the chase camera's distance now
    float m_pilot_fov{90.f};
    u32 m_pilot_cam_frame{};
    int m_pilot_view{}; // 0 behind, 1 the cockpit
    Fvector m_pilot_aim{};
    Fvector m_pilot_barrel_dir{};
    bool m_pilot_ground{};
    bool m_pilot_eject{};
    u32 m_pilot_log_time{};
    u32 m_pilot_shots{}, m_pilot_rockets{};
    Fbox m_pilot_box{}; // the fuselage (local), for the rays
    float m_pilot_rotor_r{};
    u16 m_pilot_seat_bone{u16(-1)};
    bool pilot_key(u32 bit) const;
    void pilot_set_key(int cmd, bool on, bool hold);
    void PilotStep(float dt);
    void PilotCollide(Fvector& m);
    void PilotWeapons();
    Fvector PilotSeat();

public:
    float PilotRay(const Fvector& from, const Fvector& dir, float range);
"""),
])

PILOT_CODE = r"""
// ---------------------------------------------------------------------------------------------------------------------
// portal-mod E44: a player flies the helicopter (CHolderCustom). F at the hull gets in (CActor::use_Helicopter), F gets
// out beside the cockpit. WASD: forward/back, the roll (sideways); jump/crouch: up/down; the accelerate key: faster; the
// mouse turns the view, the heading follows it; fire: the nose gun, zoom: rockets - both at the point the view looks at;
// camera keys 1 the cockpit, 2/3 behind.

// the rays skip the helicopter, its pilot, loose items, rockets and grenades
static BOOL portal_heli_ray_test(const collide::ray_defs&, CObject* O, LPVOID data)
{
    CHelicopter* H = static_cast<CHelicopter*>(data);
    if (O == static_cast<CObject*>(H) || O == static_cast<CObject*>(H->Owner()))
        return FALSE;
    if (smart_cast<CInventoryItem*>(O) || smart_cast<CCustomRocket*>(O))
        return FALSE;
    return TRUE;
}

float CHelicopter::PilotRay(const Fvector& from, const Fvector& dir, float range)
{
    collide::rq_results R;
    collide::ray_defs RD(from, dir, range, CDB::OPT_ONLYNEAREST | CDB::OPT_CULL, collide::rqtBoth);
    if (Level().ObjectSpace.RayQuery(R, RD, nullptr, this, portal_heli_ray_test, this) && R.r_count())
        return R.r_begin()->range;
    return -1.f;
}

static int portal_pilot_key_index(int cmd)
{
    switch (cmd)
    {
    case kFWD: return 0;
    case kBACK: return 1;
    case kL_STRAFE: return 2;
    case kR_STRAFE: return 3;
    case kJUMP: return 4;
    case kCROUCH: return 5;
    case kACCEL:
    case kSPRINT_TOGGLE: return 6;
    case kWPN_FIRE: return 7;
    case kWPN_ZOOM: return 8;
    }
    return -1;
}

bool CHelicopter::pilot_key(u32 bit) const
{
    if (m_pilot_keys & bit)
        return true;
    if (!(m_pilot_hold_keys & bit))
        return false;
    for (int i = 0; i < 9; ++i)
        if (bit == (1u << i))
            return Device.dwTimeGlobal - m_pilot_hold_time[i] < 150;
    return false;
}

void CHelicopter::pilot_set_key(int cmd, bool on, bool hold)
{
    const int i = portal_pilot_key_index(cmd);
    if (i < 0)
        return;
    const u32 bit = 1u << i;
    if (hold)
    {
        m_pilot_hold_keys |= bit;
        m_pilot_hold_time[i] = Device.dwTimeGlobal;
    }
    else if (on)
        m_pilot_keys |= bit;
    else
    {
        m_pilot_keys &= ~bit;
        m_pilot_hold_keys &= ~bit;
    }
}

void CHelicopter::OnKeyboardPress(int cmd)
{
    if (cmd == kCAM_1)
        m_pilot_view = 1;
    else if (cmd == kCAM_2 || cmd == kCAM_3)
        m_pilot_view = 0;
    else
        pilot_set_key(cmd, true, false);
}

void CHelicopter::OnKeyboardRelease(int cmd) { pilot_set_key(cmd, false, false); }

void CHelicopter::OnKeyboardHold(int cmd) { pilot_set_key(cmd, true, true); }

void CHelicopter::OnMouseMove(int dx, int dy)
{
    const float scale = psMouseSens * psMouseSensScale / 50.f;
    m_pilot_cam_h = angle_normalize_signed(m_pilot_cam_h - float(dx) * scale);
    m_pilot_cam_p -= (psMouseInvert.test(1) ? -1.f : 1.f) * float(dy) * scale * 3.f / 4.f;
    clamp(m_pilot_cam_p, -1.3f, 0.9f);
}

bool CHelicopter::Use(const Fvector& pos, const Fvector& dir, const Fvector& foot_pos) { return !Owner() && state() != CHelicopter::eDead && g_Alive() && !m_exploded; }

float CHelicopter::portal_pilot_gear() { return Visual() ? -Visual()->getVisData().box.min.y : 0.f; }

Fvector CHelicopter::PilotSeat()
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

bool CHelicopter::attach_Actor(CGameObject* actor)
{
    if (state() == CHelicopter::eDead || !g_Alive() || m_exploded)
        return false;
    CHolderCustom::attach_Actor(actor);
    if (!m_pilot_cam)
        m_pilot_cam = xr_new<CCameraFirstEye>(this, 0);

    IKinematics* K = smart_cast<IKinematics*>(Visual());
    LPCSTR seat = READ_IF_EXISTS(pSettings, r_string, *cNameSect(), "pilot_seat_bone", "pilot2");
    m_pilot_seat_bone = K->LL_BoneID(seat);
    const Fbox& vb = Visual()->getVisData().box;
    m_pilot_box.set(vb);
    m_pilot_rotor_r = _max(_abs(vb.min.x), _abs(vb.max.x)) * 0.85f;
    clamp(m_pilot_box.min.x, -3.2f, -1.f);
    clamp(m_pilot_box.max.x, 1.f, 3.2f);

    m_pilot_on = true;
    m_pilot_eject = false;
    m_pilot_keys = m_pilot_hold_keys = 0;
    m_pilot_vel.setHP(m_movement.currPathH, m_movement.currPathP).mul(m_movement.curLinearSpeed);
    m_pilot_turn = 0.f;
    m_pilot_vfwd_prev = 0.f;
    m_pilot_afwd = 0.f;
    m_pilot_cam_h = m_body.currBodyHPB.x;
    m_pilot_cam_p = -0.2f;
    m_pilot_cam_d = 0.f;
    m_pilot_view = 0;
    m_pilot_shots = m_pilot_rockets = 0;
    m_pilot_ground = false;
    MGunFireEnd();
    fireDispersionBase = deg2rad(pSettings->r_float(*cNameSect(), "fire_dispersion_null"));
    TurnEngineSound(true);
    Msg("* E44 heli %s piloted at (%.2f, %.2f, %.2f): box (%.2f, %.2f, %.2f)-(%.2f, %.2f, %.2f), rotor %.1f m, seat bone %s %d", cName().c_str(), XFORM().c.x, XFORM().c.y,
        XFORM().c.z, vb.min.x, vb.min.y, vb.min.z, vb.max.x, vb.max.y, vb.max.z, m_pilot_rotor_r, seat, int(m_pilot_seat_bone));
    return true;
}

void CHelicopter::detach_Actor()
{
    if (!Owner())
        return;
    CHolderCustom::detach_Actor();
    m_pilot_on = false;
    MGunFireEnd();
    UseFireTrail(m_enemy.bUseFireTrail); // the AI's dispersion back
    // the AI takes over where the player left it: still, on the spot
    m_movement.currP = XFORM().c;
    m_movement.currPathH = m_body.currBodyHPB.x;
    m_movement.currPathP = 0.f;
    m_movement.curLinearSpeed = 0.f;
    m_movement.curLinearAcc = 0.f;
    Fvector p = XFORM().c;
    m_movement.SetDestPosition(&p);
    m_stepRemains = 0.f;
    Msg("* E44 heli %s left at (%.2f, %.2f, %.2f) after %u rounds, %u rockets", cName().c_str(), p.x, p.y, p.z, m_pilot_shots, m_pilot_rockets);
}

void CHelicopter::PilotEject()
{
    if (!OwnerActor() || m_pilot_eject)
        return;
    m_pilot_eject = true;
    NET_Packet P;
    u_EventGen(P, GEG_PLAYER_DETACH_HOLDER, OwnerActor()->ID());
    P.w_u32(ID());
    u_EventSend(P);
    Msg("* E44 heli %s: the pilot thrown out", cName().c_str());
}

// beside the cockpit on the side that is free (left, then right), on the ground when it is near; else on top
Fvector CHelicopter::ExitPosition()
{
    Fmatrix M;
    M.setHPB(m_body.currBodyHPB.x, 0.f, 0.f);
    M.c.set(XFORM().c);
    const Fvector seat = PilotSeat();
    for (float side : {-1.f, 1.f})
    {
        Fvector d;
        d.set(M.i).mul(side);
        const float out = 2.6f;
        if (PilotRay(seat, d, out + 0.4f) >= 0.f)
            continue;
        Fvector p;
        p.mad(seat, d, out);
        Fvector from = p;
        from.y += 0.5f;
        const float g = PilotRay(from, Fvector{0.f, -1.f, 0.f}, 4.f);
        if (g >= 0.f)
            p.y = from.y - g + 0.05f;
        return p;
    }
    Fvector p;
    M.transform_tiny(p, Fvector{0.f, m_pilot_box.max.y + 0.3f, 0.f});
    return p;
}

// the move cut where the fuselage's rays meet the world, per world axis (it slides along what stops it)
void CHelicopter::PilotCollide(Fvector& m)
{
    const Fbox& b = m_pilot_box;
    Fmatrix M;
    M.setHPB(m_body.currBodyHPB.x, 0.f, 0.f);
    M.c.set(XFORM().c);
    const float ybot = b.min.y + 0.5f, ylo = b.min.y + 0.6f, ymid = (b.min.y + b.max.y) * 0.5f;
    const float zf = b.max.z - 0.3f, zb = b.min.z + 0.3f;
    const float margin = 0.6f;

    // down from 0.5 m above the wheels' level: the ground comes no nearer than that 0.5 m (sunk in: up out of it)
    {
        const Fvector pts[] = {{0.f, ybot, 0.f}, {0.f, ybot, zf * 0.6f}, {0.f, ybot, zb * 0.6f}, {b.min.x * 0.8f, ybot, 0.f}, {b.max.x * 0.8f, ybot, 0.f}};
        const float reach = 0.5f + _max(0.f, -m.y) + 0.3f;
        float gap = flt_max;
        for (const Fvector& lp : pts)
        {
            Fvector p;
            M.transform_tiny(p, lp);
            const float r = PilotRay(p, Fvector{0.f, -1.f, 0.f}, reach);
            if (r >= 0.f)
                gap = _min(gap, r - 0.5f);
        }
        m_pilot_ground = false;
        if (gap < flt_max)
        {
            if (m.y < -gap)
                m.y = -gap;
            if (gap + m.y < 0.05f)
                m_pilot_ground = true;
        }
    }
    // up from the middle to the rotor's height
    if (m.y > 0.f)
    {
        const float top = b.max.y - ymid;
        const Fvector pts[] = {{0.f, ymid, 0.f}, {0.f, ymid, zf * 0.5f}, {0.f, ymid, zb * 0.5f}};
        for (const Fvector& lp : pts)
        {
            Fvector p;
            M.transform_tiny(p, lp);
            const float r = PilotRay(p, Fvector{0.f, 1.f, 0.f}, top + m.y + 0.3f);
            if (r >= 0.f)
                m.y = _max(0.f, _min(m.y, r - top - 0.3f));
        }
    }
    M.c.y += m.y;
    // sideways, world x then z: the nose, the tail, the middle, low and at mid height, the wing tips; the rotor's disc
    // from its hub
    const Fvector pts[] = {{0.f, ymid, zf}, {0.f, ymid, zb}, {0.f, ymid, 0.f}, {0.f, ylo, zf * 0.8f}, {0.f, ylo, zb * 0.6f}, {b.min.x + 0.2f, ylo, 0.f}, {b.max.x - 0.2f, ylo, 0.f}};
    for (int ax = 0; ax < 3; ax += 2)
    {
        float& c = ax == 0 ? m.x : m.z;
        if (_abs(c) < 1e-4f)
            continue;
        Fvector d{0.f, 0.f, 0.f};
        (ax == 0 ? d.x : d.z) = c > 0.f ? 1.f : -1.f;
        float allow = _abs(c);
        for (const Fvector& lp : pts)
        {
            Fvector p;
            M.transform_tiny(p, lp);
            const float r = PilotRay(p, d, allow + margin);
            if (r >= 0.f)
                allow = _max(0.f, _min(allow, r - margin));
        }
        if (m_pilot_rotor_r > 1.f)
        {
            Fvector p;
            M.transform_tiny(p, Fvector{0.f, b.max.y - 0.3f, 0.f});
            const float r = PilotRay(p, d, allow + m_pilot_rotor_r);
            if (r >= 0.f)
                allow = _max(0.f, _min(allow, r - m_pilot_rotor_r));
        }
        c = c > 0.f ? allow : -allow;
        (ax == 0 ? M.c.x : M.c.z) += c;
    }
}

// the player's flight: a hover that answers the keys - the velocity eases to what they ask in the heading's frame, the
// heading follows the view's, the nose dips with the speed and the acceleration, it banks into strafes and turns
void CHelicopter::PilotStep(float dt)
{
    clamp(dt, 0.f, 0.05f);
    if (dt <= 0.f)
        return;
    float& H = m_body.currBodyHPB.x;
    float& P = m_body.currBodyHPB.y;
    float& B = m_body.currBodyHPB.z;

    const float in_f = (pilot_key(ePilotFwd) ? 1.f : 0.f) - (pilot_key(ePilotBack) ? 1.f : 0.f);
    const float in_s = (pilot_key(ePilotRight) ? 1.f : 0.f) - (pilot_key(ePilotLeft) ? 1.f : 0.f);
    const float in_u = (pilot_key(ePilotUp) ? 1.f : 0.f) - (pilot_key(ePilotDown) ? 1.f : 0.f);
    const bool boost = pilot_key(ePilotBoost);
    const bool parked = m_pilot_ground && in_u <= 0.f; // on its wheels: no turning, no sliding

    // the heading turns toward the view's (up to 63 deg/s), with a little inertia
    const float want_turn = parked ? 0.f : clampr(angle_difference_signed(m_pilot_cam_h, H) * 2.2f, -1.1f, 1.1f);
    m_pilot_turn += clampr(want_turn - m_pilot_turn, -3.f * dt, 3.f * dt);
    H = angle_normalize_signed(H + m_pilot_turn * dt);
    Fvector f, r;
    f.set(-_sin(H), 0.f, _cos(H));
    r.set(_cos(H), 0.f, _sin(H));

    // the velocity eases to what the keys ask
    Fvector want{0.f, 0.f, 0.f};
    if (!parked)
    {
        want.mad(f, in_f * (in_f > 0.f ? (boost ? 50.f : 32.f) : 12.f));
        want.mad(r, in_s * 14.f);
    }
    Fvector vh{m_pilot_vel.x, 0.f, m_pilot_vel.z};
    Fvector dv;
    dv.sub(want, vh);
    const float acc = parked ? 15.f : (in_f != 0.f || in_s != 0.f) ? (boost ? 12.f : 9.f) : 7.f;
    const float dvm = dv.magnitude();
    if (dvm > acc * dt)
        dv.mul(acc * dt / dvm);
    vh.add(dv);
    m_pilot_vel.x = vh.x;
    m_pilot_vel.z = vh.z;
    const float wy = in_u * (in_u > 0.f ? 9.f : 11.f);
    m_pilot_vel.y += clampr(wy - m_pilot_vel.y, -8.f * dt, 8.f * dt);

    // the move, cut by the rays; what they take off it the velocity loses
    Fvector m;
    m.mul(m_pilot_vel, dt);
    const Fvector m0 = m;
    PilotCollide(m);
    if (_abs(m.x) < _abs(m0.x) - 1e-4f)
        m_pilot_vel.x = 0.f;
    if (_abs(m.z) < _abs(m0.z) - 1e-4f)
        m_pilot_vel.z = 0.f;
    if (m.y > m0.y + 1e-4f || m.y < m0.y - 1e-4f)
        m_pilot_vel.y = 0.f;

    // the attitude: the nose down with the speed and the acceleration, banked into strafes and turns
    const float vf = m_pilot_vel.dotproduct(f), vs = m_pilot_vel.dotproduct(r);
    m_pilot_afwd += ((vf - m_pilot_vfwd_prev) / dt - m_pilot_afwd) * _min(1.f, dt * 4.f);
    m_pilot_vfwd_prev = vf;
    float wantP = -(vf * 0.008f + m_pilot_afwd * 0.035f);
    float wantB = vs * 0.03f - m_pilot_turn * (0.15f + _abs(vf) * 0.012f);
    if (m_pilot_ground)
        wantP = wantB = 0.f;
    clamp(wantP, -0.42f, 0.3f);
    clamp(wantB, -0.55f, 0.55f);
    P += (wantP - P) * _min(1.f, dt * 2.5f);
    B += (wantB - B) * _min(1.f, dt * 2.5f);

    Fvector pos;
    pos.add(XFORM().c, m);
    XFORM().setHPB(H, P, B);
    XFORM().translate_over(pos);
    // the AI's state kept with it (scripts read it; the AI goes on from here)
    m_movement.currP = pos;
    m_movement.currPathH = H;
    m_movement.currPathP = 0.f;
    m_movement.curLinearSpeed = m_pilot_vel.magnitude();

    if (Device.dwTimeGlobal >= m_pilot_log_time)
    {
        m_pilot_log_time = Device.dwTimeGlobal + 1000;
        Msg("* E44 heli at (%.1f, %.1f, %.1f) v (%.1f, %.1f, %.1f) %.1f m/s, heading %.0f, pitch %.0f, bank %.0f, %s, keys %03x, view %.0f/%.0f, aim (%.1f, %.1f, %.1f), %u rounds, %u rockets",
            pos.x, pos.y, pos.z, m_pilot_vel.x, m_pilot_vel.y, m_pilot_vel.z, m_pilot_vel.magnitude(), rad2deg(H), rad2deg(P), rad2deg(B), m_pilot_ground ? "on the ground" : "flying",
            m_pilot_keys | m_pilot_hold_keys, rad2deg(m_pilot_cam_h), rad2deg(m_pilot_cam_p), m_pilot_aim.x, m_pilot_aim.y, m_pilot_aim.z, m_pilot_shots, m_pilot_rockets);
    }
}

// the turret and the rockets aim at the point the view looks at
void CHelicopter::PilotWeapons()
{
    UpdateMGunDir();
    angle_lerp(m_cur_rot.x, m_tgt_rot.x, PI_MUL_2, Device.fTimeDelta);
    angle_lerp(m_cur_rot.y, m_tgt_rot.y, PI_MUL_2, Device.fTimeDelta);
    if (!m_allow_fire) // out of the turret's reach or still turning: the rounds go where the barrel points
        m_fire_dir.set(m_pilot_barrel_dir);
    if (pilot_key(ePilotFire))
    {
        if (!IsWorking())
            MGunFireStart();
    }
    else if (IsWorking())
        MGunFireEnd();
    MGunUpdateFire();
    if (pilot_key(ePilotRocket) && Device.dwTimeGlobal - m_last_rocket_attack > 400)
    {
        startRocket(m_last_launched_rocket == 1 ? 2 : 1);
        m_last_rocket_attack = Device.dwTimeGlobal;
    }
}

// the view: the world heading/pitch from the mouse; behind - over the helicopter and back along the view, pulled in by
// what stands behind; the cockpit - the pilot's eyes. The guns' aim: the view's ray from abreast of the helicopter on
void CHelicopter::cam_Update(float dt, float fov)
{
    if (!m_pilot_cam)
        return;
    Fmatrix V;
    V.setHPB(m_pilot_cam_h, m_pilot_cam_p, 0.f);
    const Fvector dir = V.k;
    Fvector P;
    if (m_pilot_view == 1)
    {
        P = PilotSeat();
        P.mad(XFORM().j, 0.75f);
    }
    else
    {
        Fvector pivot = XFORM().c;
        pivot.y += _max(2.f, m_pilot_box.max.y + 1.5f);
        const float want = 1.2f * _max(m_pilot_box.max.z - m_pilot_box.min.z, 8.f);
        Fvector back;
        back.invert(dir);
        const float r = PilotRay(pivot, back, want + 0.5f);
        const float d = r >= 0.f ? _max(1.f, r - 0.5f) : want;
        if (Device.dwFrame != m_pilot_cam_frame)
        {
            m_pilot_cam_frame = Device.dwFrame;
            if (m_pilot_cam_d <= 0.f || d < m_pilot_cam_d)
                m_pilot_cam_d = d; // in at once (never through a wall), out slowly
            else
                m_pilot_cam_d += (d - m_pilot_cam_d) * _min(1.f, dt * 2.f);
        }
        P.mad(pivot, back, _min(m_pilot_cam_d, d));
    }
    m_pilot_cam->vPosition.set(P);
    m_pilot_cam->vDirection.set(dir);
    m_pilot_cam->vNormal.set(V.j);
    m_pilot_cam->yaw = -m_pilot_cam_h;
    m_pilot_cam->pitch = -m_pilot_cam_p;
    m_pilot_cam->roll = 0.f;
    m_pilot_cam->f_fov = fov;

    Fvector to_c;
    to_c.sub(XFORM().c, P);
    Fvector A;
    A.mad(P, dir, _max(0.f, to_c.dotproduct(dir)));
    const float ar = PilotRay(A, dir, 800.f);
    m_pilot_aim.mad(A, dir, ar >= 0.f ? ar : 800.f);

    Level().Cameras().UpdateFromCamera(m_pilot_cam);
}

void CHelicopter::UpdateEx(float fov)
{
    m_pilot_fov = fov;
    if (m_pilot_on && OwnerActor() && OwnerActor()->IsMyCamera())
    {
        cam_Update(Device.fTimeDelta, fov);
        OwnerActor()->Cameras().UpdateFromCamera(Camera());
        OwnerActor()->Cameras().ApplyDevice();
    }
}
"""

patch("xrGame/Helicopter.cpp", [
    ('#include "physicscommon.h"\n', "after", """#include "actor.h" // portal-mod E44
#include "ActorEffector.h"
#include "CameraFirstEye.h"
#include "../xr_3da/CameraManager.h"
#include "xr_level_controller.h"
#include "xrMessages.h"
#include "inventory_item.h"
#include "CustomRocket.h"
"""),
    ("""    HUD_SOUND::DestroySound(m_sndShotRocket);
}""", "replace", """    HUD_SOUND::DestroySound(m_sndShotRocket);
    xr_delete(m_pilot_cam); // portal-mod E44
}"""),
    ("""    m_movement.Update();

    m_stepRemains += Device.fTimeDelta;
    while (m_stepRemains > STEP)
    {
        MoveStep();
        m_stepRemains -= STEP;
    }
""", "replace", """    if (m_pilot_on) // portal-mod E44: a player flies it - the AI's movement is off
        PilotStep(Device.fTimeDelta);
    else
    {
        m_movement.Update();

        m_stepRemains += Device.fTimeDelta;
        while (m_stepRemains > STEP)
        {
            MoveStep();
            m_stepRemains -= STEP;
        }
    }
"""),
    ("""    m_enemy.Update();
    // weapon
    UpdateWeapons();
    UpdateHeliParticles();

    IKinematics* K = smart_cast<IKinematics*>(Visual());
    K->CalculateBones();
}""", "replace", """    if (m_pilot_on) // portal-mod E44: the player's guns aim where the view looks
        PilotWeapons();
    else
    {
        m_enemy.Update();
        // weapon
        UpdateWeapons();
    }
    UpdateHeliParticles();

    IKinematics* K = smart_cast<IKinematics*>(Visual());
    K->CalculateBones();

    // portal-mod E44: the pilot in the seat; the view follows this frame's move
    if (m_pilot_on && Owner())
    {
        Fmatrix M;
        M.setHPB(m_body.currBodyHPB.x, 0.f, 0.f);
        M.c = PilotSeat();
        Owner()->XFORM().set(M);
        if (OwnerActor() && OwnerActor()->IsMyCamera())
        {
            cam_Update(Device.fTimeDelta, m_pilot_fov);
            OwnerActor()->Cameras().UpdateFromCamera(Camera());
            OwnerActor()->Cameras().ApplyDevice();
        }
    }
}"""),
    ("""void CHelicopter::net_Relcase(CObject* O)
{
    CExplosive::net_Relcase(O);
    inherited::net_Relcase(O);
}""", "after", "\n" + PILOT_CODE),
])

patch("xrGame/HelicopterWeapon.cpp", [
    ("""    if (m_enemy.bUseFireTrail)
    {
        Fvector enemy_pos = m_enemy.destEnemyPos;""", "replace", """    if (m_enemy.bUseFireTrail && !m_pilot_on) // portal-mod E44: the pilot's rounds go at his aim
    {
        Fvector enemy_pos = m_enemy.destEnemyPos;"""),
    ("""    FireBullet(fire_pos, fire_dir, fireDispersionBase, m_CurrentAmmo, ID(), ID(), TRUE);
""", "after", """    if (m_pilot_on)
        ++m_pilot_shots; // portal-mod E44
"""),
    ("""    if (!m_use_mgun_on_attack)
        return;

    if (FALSE == IsWorking() && m_enemy.bUseFireTrail)""", "replace", """    if (!m_use_mgun_on_attack && !m_pilot_on) // portal-mod E44: the pilot's gun works whatever the AI's switch
        return;

    if (FALSE == IsWorking() && m_enemy.bUseFireTrail && !m_pilot_on)"""),
    ("""    m_fire_dir.sub(m_enemy.destEnemyPos, m_fire_pos).normalize_safe();
""", "replace", """    m_pilot_barrel_dir = m_fire_dir; // portal-mod E44: where the barrel points
    const Fvector& tgt = m_pilot_on ? m_pilot_aim : m_enemy.destEnemyPos; // portal-mod E44: the pilot aims with the view
    m_fire_dir.sub(tgt, m_fire_pos).normalize_safe();
"""),
    ("""    XFi.transform_tiny(dep, m_enemy.destEnemyPos);""", "replace", """    XFi.transform_tiny(dep, tgt);"""),
    ("""    if ((getRocketCount() >= 1) && m_use_rocket_on_attack)""", "replace",
     """    if ((getRocketCount() >= 1) && (m_use_rocket_on_attack || m_pilot_on)) // portal-mod E44"""),
    ("""        dir.sub(m_enemy.destEnemyPos, rocketXFORM.c).normalize_safe();
        vel.mul(dir, CRocketLauncher::m_fLaunchSpeed);
""", "replace", """        dir.sub(m_pilot_on ? m_pilot_aim : m_enemy.destEnemyPos, rocketXFORM.c).normalize_safe(); // portal-mod E44
        vel.mul(dir, CRocketLauncher::m_fLaunchSpeed);
        if (m_pilot_on) // portal-mod E44: off a moving helicopter
        {
            vel.add(m_pilot_vel);
            ++m_pilot_rockets;
        }
"""),
])

patch("xrGame/Helicopter2.cpp", [
    ("""    if (state() == CHelicopter::eDead)
        return;
    CEntity::Die(NULL);""", "replace", """    if (state() == CHelicopter::eDead)
        return;
    PilotEject(); // portal-mod E44: the pilot is thrown out
    CEntity::Die(NULL);"""),
])

patch("xrGame/helicopter_script.cpp", [
    ("""                  .def("GetState", &CHelicopter::state_script)
""", "after", """                  .def("piloted", &CHelicopter::portal_piloted) // portal-mod E44
                  .def("pilot_gear", &CHelicopter::portal_pilot_gear)
"""),
])

patch("xrGame/Actor.h", [
    ("""    bool use_MountedWeapon(CHolderCustom* object);
""", "after", """    bool use_Helicopter(CHolderCustom* object); // portal-mod E44
"""),
])

patch("xrGame/ActorInput.cpp", [
    ('#include "Car.h"\n', "after", '#include "helicopter.h" // portal-mod E44\n'),
    ("""        else if (holderGO->CLS_ID == CLSID_OBJECT_W_MOUNTED || holderGO->CLS_ID == CLSID_OBJECT_W_STATMGUN)
            b = use_MountedWeapon(0);
""", "after", """        else if (smart_cast<CHelicopter*>(holderGO)) // portal-mod E44
            b = use_Helicopter(0);
"""),
    ("""        if (smart_cast<CCar*>(holder))
            b = use_Vehicle(holder);
""", "after", """        if (smart_cast<CHelicopter*>(holder)) // portal-mod E44
            b = use_Helicopter(holder);
"""),
])

patch("xrGame/ActorVehicle.cpp", [
    ("""    m_pending_car = car;
    m_pending_car_frames = 10;
}""", "after", """

// portal-mod E44: into and out of a helicopter the player flies: seated, the character's physics body is taken away (the
// helicopter carries the player's XFORM) and the weapon put away; out, the body comes back beside the cockpit with the
// helicopter's velocity, looking the way the view looked
bool CActor::use_Helicopter(CHolderCustom* object)
{
    if (m_holder)
    {
        if (object && m_holder != object)
            return true;
        CGameObject* GO = smart_cast<CGameObject*>(m_holder);
        const Fvector pos = m_holder->ExitPosition();
        const Fvector vel = m_holder->ExitVelocity();
        const float yaw = m_holder->Camera() ? m_holder->Camera()->yaw : -r_model_yaw;
        m_holder->detach_Actor();
        m_holder = NULL;
        XFORM().setHPB(-yaw, 0.f, 0.f);
        XFORM().c.set(pos);
        character_physics_support()->movement()->CreateCharacter();
        character_physics_support()->movement()->SetPosition(pos);
        character_physics_support()->movement()->SetVelocity(vel);
        r_model_yaw = -yaw;
        r_torso.yaw = r_model_yaw;
        r_model_yaw_dest = r_model_yaw;
        cam_Active()->yaw = yaw;
        cam_Active()->pitch = 0.f;
        SetWeaponHideState(INV_STATE_CAR, false);
        Msg("* E44 the player out of %s at (%.2f, %.2f, %.2f), %.1f m/s", GO->cName().c_str(), pos.x, pos.y, pos.z, vel.magnitude());
        this->callback(GameObject::eDetachVehicle)(GO->lua_game_object());
        return true;
    }
    if (!object)
        return false;
    Fvector center;
    Center(center);
    if (!object->Use(Device.vCameraPosition, Device.vCameraDirection, center) || !object->attach_Actor(this))
        return false;
    character_physics_support()->movement()->DestroyCharacter();
    PickupModeOff();
    mstate_wishful = 0;
    m_holder = object;
    if (pCamBobbing)
    {
        Cameras().RemoveCamEffector(eCEBobbing);
        pCamBobbing = NULL;
    }
    SetWeaponHideState(INV_STATE_CAR, true);
    this->callback(GameObject::eAttachVehicle)(smart_cast<CGameObject*>(object)->lua_game_object());
    return true;
}"""),
])

patch("xrGame/Actor.cpp", [
    ('#include "Car.h"\n', "after", '#include "helicopter.h" // portal-mod E44\n'),
    ("""setVisible(!character_physics_support()->IsRemoved() && (!hud_view || portal_mod::cine));""", "replace",
     """setVisible(!character_physics_support()->IsRemoved() && (!hud_view || portal_mod::cine) && !(m_holder && smart_cast<CHelicopter*>(m_holder))); // portal-mod E44: not drawn in a helicopter;"""),
])

patch("xrGame/level_script.cpp", [
    ("""    Level().IR_OnMouseWheel(vol);
}
""", "after", """// portal-mod E44: a mouse move as the player's (a lab scenario flies the helicopter with it)
void send_event_mouse_move(int dx, int dy) { Level().IR_OnMouseMove(dx, dy); }
"""),
    ("""def("send_event_mouse_wheel", &send_event_mouse_wheel),""", "replace",
     """def("send_event_mouse_wheel", &send_event_mouse_wheel), def("send_event_mouse_move", &send_event_mouse_move), // portal-mod E44"""),
])

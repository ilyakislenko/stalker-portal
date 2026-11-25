"""portal-mod engine patch E46: F gets into a car and out of it the way a player expects (user, 2026-11-24: a car or a
bike to drive - "сесть по F, ехать на WASD, выйти по F").

CCar::Use (the actor's Use on a car, CActor::use_Vehicle) went by the doors only. Getting in needed an open door, the
look crossing the closed door's rectangle and the eye inside the wedge the door swept between its closed and open planes
(CCar::SDoor::CanEnter / IsInArea); the Niva's door opens about 52 deg, and the player's 0.7 m physics box does not fit in
that wedge - standing there it pushes the leaf shut, so in the lab F never got anyone in (runs 3-5: the door closed, the
tip "Открыть дверь (F)" on and on). Getting out needed the look through the open door (CanExit / TestPass); looking
anywhere else F did nothing, and a door hit by the use ray from inside was closed instead.

Now, when the doors' own test fails:
  - outside: F on the car (CActor::ActorUse has already found it under the crosshair within take_dist) gets in; the door
    nearest the player swings open (SDoor::Open) as he sits down;
  - inside: F gets out on the driver's side - the door there opened, the exit point 0.6 m out from the door (its middle:
    the bone OBB in the bind pose) and 0.6 m behind the seat, clear of the door's swing, 0.3 m above the car's root; if a
    static ray from inside to that point
    (at waist height) is blocked, the other side; with both blocked F does nothing, as before.
The doors' own test still goes first, so getting in or out through an open door the vanilla way is unchanged.
Only xrGame/Car.cpp. Drivable cars come from the mod's scripts (pm_car.script).
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E46"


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


OLD_USE = """bool CCar::Use(const Fvector& pos, const Fvector& dir, const Fvector& foot_pos)
{
    xr_map<u16, SDoor>::iterator i;

    if (!Owner())
    {
        if (Enter(pos, dir, foot_pos))
            return true;
    }

    RQR.r_clear();
    collide::ray_defs Q(pos, dir, 3.f, CDB::OPT_CULL, collide::rqtObject); // CDB::OPT_ONLYFIRST CDB::OPT_ONLYNEAREST
    VERIFY(!fis_zero(Q.dir.square_magnitude()));
    if (collidable.model && collidable.model->RayQuery(RQR, Q))
    {
        collide::rq_results& R = RQR;
        int y = R.r_count();
        for (int k = 0; k < y; ++k)
        {
            collide::rq_result* I = R.r_begin() + k;
            if (is_Door((u16)I->element, i))
            {
                bool front = i->second.IsFront(pos, dir);
                if ((Owner() && !front) || (!Owner() && front))
                    i->second.Use();
                if (i->second.state == SDoor::broken)
                    break;
                return false;
            }
        }
    }

    if (Owner())
        return Exit(pos, dir);

    return false;
}
"""

NEW_USE = """// portal-mod E46: a door's middle in the car model's own frame (its bone OBB in the bind pose)
static Fvector portal_mod_door_middle(IKinematics* K, u16 bone_id)
{
    static xr_vector<Fmatrix> bind;
    K->LL_GetBindTransform(bind);
    Fvector c;
    bind[bone_id].transform_tiny(c, K->LL_GetData(bone_id).obb.m_translate);
    return c;
}

// portal-mod E46: the doors' own tests first (an open door, the look through it); when they say no, F still gets in
// or out - the vanilla door toggling by the use ray is gone (it closed the door the player was looking through)
bool CCar::Use(const Fvector& pos, const Fvector& dir, const Fvector& foot_pos)
{
    if (!Owner())
    {
        if (Enter(pos, dir, foot_pos))
            return true;
        // portal-mod E46: F on the car gets in - the doors' wedge test lets no one in (the player's body shuts the door);
        // the door nearest the player opens as he sits down
        IKinematics* K = smart_cast<IKinematics*>(Visual());
        Fmatrix inv;
        inv.invert(XFORM());
        Fvector local;
        inv.transform_tiny(local, foot_pos);
        SDoor* nearest = nullptr;
        float best = flt_max;
        for (auto& it : m_doors)
        {
            const float d = portal_mod_door_middle(K, it.first).distance_to(local);
            if (d < best)
            {
                best = d;
                nearest = &it.second;
            }
        }
        if (nearest && nearest->state != SDoor::broken)
            nearest->Open();
        Msg("* E46 into %s (the doors' own test said no)", cName().c_str());
        return true;
    }
    else
    {
        if (Exit(pos, dir))
            return true;
        // portal-mod E46: F inside gets out whatever the view: on the driver's side (else the other), the door there opened,
        // 0.6 m out from the door and 0.6 m behind the seat (clear of the door's swing)
        IKinematics* K = smart_cast<IKinematics*>(Visual());
        const float driver_side = m_sits_transforms.c.x < 0.f ? -1.f : 1.f;
        for (const float side : {driver_side, -driver_side})
        {
            SDoor* door = nullptr;
            Fvector mid{};
            for (auto& it : m_doors)
            {
                const Fvector m = portal_mod_door_middle(K, it.first);
                if (m.x * side > 0.f && (!door || _abs(m.x) > _abs(mid.x)))
                {
                    door = &it.second;
                    mid = m;
                }
            }
            if (!door)
                continue;
            Fvector out_local, from_local, out_w, from_w, d;
            out_local.set(mid.x + side * 0.6f, 0.3f, m_sits_transforms.c.z - 0.6f);
            from_local.set(m_sits_transforms.c.x, 1.0f, m_sits_transforms.c.z);
            XFORM().transform_tiny(out_w, out_local);
            XFORM().transform_tiny(from_w, from_local);
            Fvector waist;
            waist.set(out_w.x, out_w.y + 0.7f, out_w.z);
            d.sub(waist, from_w);
            const float dist = d.magnitude();
            if (dist > EPS_L)
            {
                d.div(dist);
                collide::rq_result R;
                if (Level().ObjectSpace.RayPick(from_w, d, dist, collide::rqtStatic, R, this))
                    continue;
            }
            if (door->state != SDoor::broken)
                door->Open();
            m_exit_position.set(out_w);
            Msg("* E46 out of %s at (%.2f, %.2f, %.2f)", cName().c_str(), out_w.x, out_w.y, out_w.z);
            return true;
        }
        return false;
    }
}
"""

patch("xrGame/Car.cpp", [(OLD_USE, "replace", NEW_USE)])

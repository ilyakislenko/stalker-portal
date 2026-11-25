"""portal-mod engine patch E47: the pilot of a helicopter (E44) is inside its hull (the flyable Mi-24, 2026-11-24).

Take heli_04: a rooftop sniper killed the player in the cockpit with one shot ("Игра окончена" over the hovering
Mi-24). While the actor is a holder's passenger its body is hidden (E44) but stays where E44 puts it each frame -
standing on the pilot's seat, so its head and chest stick up through the canopy - and its hit boxes still take
bullets; one head shot is more than the whole health, and a dead actor's input is off, so the helicopter flew on with
the last keys held.
Now:
  - CActor::Hit: while the actor flies a CHelicopter, bullets, blows and blasts (fire wound, wound, wound_2, strike,
    explosion, physic strike) go to the helicopter instead (its own hit rules: a bone-less hit, so the hull's
    hit_type_k; the helicopter's own rockets do nothing to either); radiation, burns, psi and the rest still reach the
    pilot;
  - CHelicopter::PilotStep: a dead pilot holds no keys (the helicopter hangs where it is);
  - CHelicopter::OnKeyboardPress: F1 (cam_1) switches the cockpit <-> behind, cam_2/cam_3 behind; each change is a
    "* E44 heli ...: view ..." line in the log. Take heli_06 stayed in the cockpit after F2: SoC's profile binds no key
    to cam_2/cam_3 (only the car's lab test binds F2/F3 for its run) - take heli_07's probe F2 logged nothing, F1 both
    ways did.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E47"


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


patch("xrGame/Actor.cpp", [
    ("""void CActor::Hit(SHit* pHDS)
{
    pHDS->aim_bullet = false;
""", "after", """
    // portal-mod E47: the pilot of a helicopter sits inside its hull - what would strike the actor's hidden body
    // (standing on the seat, its head up through the canopy) strikes the helicopter
    if (m_holder && g_Alive())
        if (CHelicopter* heli = smart_cast<CHelicopter*>(m_holder))
        {
            const ALife::EHitType t = pHDS->hit_type;
            if (t == ALife::eHitTypeFireWound || t == ALife::eHitTypeWound || t == ALife::eHitTypeWound_2 || t == ALife::eHitTypeStrike ||
                t == ALife::eHitTypeExplosion || t == ALife::eHitTypePhysicStrike)
            {
                if (pHDS->who != heli)
                {
                    SHit H = *pHDS;
                    H.boneID = u16(-1);
                    heli->Hit(&H);
                }
                return;
            }
        }
"""),
])

patch("xrGame/Helicopter.cpp", [
    ("""void CHelicopter::PilotStep(float dt)
{
    clamp(dt, 0.f, 0.05f);
    if (dt <= 0.f)
        return;
""", "after", """    if (OwnerActor() && !OwnerActor()->g_Alive()) // portal-mod E47: a dead pilot holds no keys (it hangs there)
        m_pilot_keys = m_pilot_hold_keys = 0;
"""),
    ("""    if (cmd == kCAM_1)
        m_pilot_view = 1;
    else if (cmd == kCAM_2 || cmd == kCAM_3)
        m_pilot_view = 0;
    else
        pilot_set_key(cmd, true, false);
""", "replace", """    if (cmd == kCAM_1 || cmd == kCAM_2 || cmd == kCAM_3)
    {
        // portal-mod E47: F1 switches the cockpit <-> behind (take heli_06: F2 never brought it back), F2/F3 behind
        m_pilot_view = cmd == kCAM_1 ? 1 - m_pilot_view : 0;
        Msg("* E44 heli %s: view %s (cam key %d)", cName().c_str(), m_pilot_view ? "the cockpit" : "behind", int(cmd - kCAM_1) + 1);
    }
    else
        pilot_set_key(cmd, true, false);
"""),
])

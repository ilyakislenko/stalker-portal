"""portal-mod engine patch E29: a helicopter takes the hit its callback hands back (the T-800 video, 2026-11-16).

CHelicopter::Hit copies the hit, passes the copy to the entity_alive_before_hit callback (scripts may change its power
or set ignore_flag), honours ignore_flag - and then took the damage, the bone and the hit type from the original hit,
so a script's change of power never reached a helicopter. The dual-wield mod (pm_dual.script: two rifles fire both at
once, every hit at double power - set in that callback) did nothing to a helicopter: the user's idea (two AKs off the
Agroprom soldiers at the Mi-24's tail rotor, "to bring it down faster") needs the doubled hit to land. Now the damage,
the bone and the type come from the callback's copy, as in CEntityAlive.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E29"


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


patch("xrGame/Helicopter2.cpp", [
    ("""    bonesIt It = m_hitBones.find(pHDS->bone());
    if (It != m_hitBones.end() && pHDS->hit_type == ALife::eHitTypeFireWound)
    {
        float curHealth = GetfHealth();
        curHealth -= pHDS->damage() * It->second * 1000.0f;
""", "replace",
     """    // portal-mod E29: the damage, the bone and the type from the callback's copy (a script's change of power lands)
    bonesIt It = m_hitBones.find(HDS.bone());
    if (It != m_hitBones.end() && HDS.hit_type == ALife::eHitTypeFireWound)
    {
        float curHealth = GetfHealth();
        curHealth -= HDS.damage() * It->second * 1000.0f;
"""),
    ("""        float hit_power = pHDS->damage();
        hit_power *= m_HitTypeK[pHDS->hit_type];
""", "replace",
     """        float hit_power = HDS.damage(); // portal-mod E29
        hit_power *= m_HitTypeK[HDS.hit_type];
"""),
])

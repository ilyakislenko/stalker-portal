"""portal-mod engine patch E35: a puppet's all-parts cycle gives its length (the T-800 video, 2026-11-17).

The Agroprom underground's controller scene drives the controller as an E33 puppet through its four psi stages
(psy_attack_0..3). o:puppet_cycle(name, speed) returned 0 for them: those motions play on every bone part at once
(bone_or_part = BI_NONE) and CKinematicsAnimated::LL_PlayCycle returns no blend then (it plays each part and returns
0), so the script could not time the stages. Now the length comes from part 0's newest blend.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E35"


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



patch("xrGame/ai/monsters/control_animation.cpp", [
    ("""    CBlend* b = m_skeleton_animated->PlayCycle(m, TRUE);
    if (!b)
        return 0.f;""", "replace", """    CBlend* b = m_skeleton_animated->PlayCycle(m, TRUE);
    if (!b) // portal-mod E35: an all-parts motion (the controller's psy_attack_N) - LL_PlayCycle returns no blend then
    {
        const u32 n = m_skeleton_animated->LL_PartBlendsCount(0);
        b = n ? m_skeleton_animated->LL_PartBlend(0, n - 1) : nullptr;
    }
    if (!b)
        return 0.f;"""),
])

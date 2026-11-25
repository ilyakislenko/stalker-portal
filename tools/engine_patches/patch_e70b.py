r"""portal-mod engine patch E70b: dual wield split targeting in the third person (a scene's camera: E36/E39's two-gun
pose, E40's left gun). E39 poses the left arm as the right arm's mirror image, so both point at the one aim point; with
a left target (E70: scripts\pm_dual_aim.script's lock, or level.dual_aim_set) the left arm from the upper arm down is
turned about the shoulder by the least turn taking that mirrored aim to the target - eased like the HUD's arm, within
75 deg of it - and the left gun with it; a round from the left hand leaves that gun's muzzle for the target once the arm
is on it (within 6 deg).
Files: xrGame/portal_mod_dualaim.{h,cpp} (copied again from tools/engine_patches/e70/), ActorAnimation.cpp
(CActor::TpMirrorCallback's end), Weapon.cpp (CWeapon::TpDualLeftXform). Needs E70 applied first.
"""
import shutil
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
HERE = Path(__file__).resolve().parent
MARK = "portal-mod E70b"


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


def main():
    if "portal-mod E70" not in (ENG / "xrGame" / "player_hud.cpp").read_text(encoding="utf-8-sig"):
        raise SystemExit("apply patch_e70.py first")
    for f in ("portal_mod_dualaim.h", "portal_mod_dualaim.cpp"):
        shutil.copyfile(HERE / "e70" / f, ENG / "xrGame" / f)
        print("copied", f)
    patch(r"xrGame\ActorAnimation.cpp", [
        ('#include "player_hud.h"\n', "after", '#include "portal_mod_dualaim.h" // portal-mod E70b: the left arm at its own target\n'),
        ("    M.k.set(HRQ.k);\n}\n", "replace",
         "    M.k.set(HRQ.k);\n"
         "    pm_dualaim::tp_left_turn(A, K, m->l, M); // portal-mod E70b: the mirrored arm turned at the left gun's target\n}\n"),
    ])
    patch(r"xrGame\Weapon.cpp", [
        ('#include "../xr_3da/x_ray.h"\n', "after", '#include "portal_mod_dualaim.h" // portal-mod E70b\n'),
        ("    m2m.set(i2, j2, k2, c2);\n", "after",
         "    pm_dualaim::tp_left_gun(pA, HL.c, m2m); // portal-mod E70b: the left gun turned with its arm\n"),
    ])


if __name__ == "__main__":
    main()

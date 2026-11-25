"""The T-800 that walks like a zombie (user 2026-11-21, part 2's Yantar: "the robot studies the zombies' gait and walks
like them so as not to draw attention"): a copy of a character .ogf whose motion refs get actors\\zombie_animation
after actors\\stalker_animation, as the game's own zombies have it (stalker_zombie*.ogf: "actors\\stalker_animation,
actors\\zombie_animation,actors\\critical_hit_grup_1" - the later file's cycles win: norm_walk_fwd_*, norm_torso_*_walk_*,
norm_idle, turns...). The actor plays the same motion names (ActorAnimation.cpp), so worn as the actor's visual it
walks like a zombie in third person with no engine change.

  python tools/t800_zwalk.py <src.ogf> <out.ogf>
"""
import struct
import sys

OGF_S_MOTION_REFS = 0x13
ZOMBIE = "actors\\zombie_animation"


def main(src, out):
    b = open(src, "rb").read()
    res, i, done = bytearray(), 0, False
    while i + 8 <= len(b):
        cid, size = struct.unpack_from("<II", b, i)
        data = b[i + 8:i + 8 + size]
        if cid & 0x7FFFFFFF == OGF_S_MOTION_REFS:
            refs = data.split(b"\x00")[0].decode("ascii").split(",")
            if ZOMBIE not in refs:
                at = refs.index("actors\\stalker_animation") + 1 if "actors\\stalker_animation" in refs else 0
                refs.insert(at, ZOMBIE)
            print("motion refs:", ",".join(refs))
            data = (",".join(refs)).encode("ascii") + b"\x00"
            done = True
        res += struct.pack("<II", cid, len(data)) + data
        i += 8 + size
    if not done:
        sys.exit("no OGF_S_MOTION_REFS chunk (0x13) in " + src)
    open(out, "wb").write(bytes(res))
    print("wrote", out, len(res), "bytes")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

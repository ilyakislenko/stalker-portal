r"""portal-mod engine patch E53e: a sound rewound to a point further back than the sound timer has run no longer kills
the game.

The E53 replay starts a sound that began before the replay's moment and rewinds it there (set_time). The emitter turns
the rewind into a start time: fTimeStarted = timer - rewind / pitch. At the replay's x0.25 the pitch is 0.25, so a long
sound (an ambient loop, tens of seconds in) rewound a few minutes after the game came up gave a start before the timer's
zero, and an R_ASSERT2 there was fatal (the combined test, take all_12: "fTimeStarted >= 0.0f", "Possible error in
sound rewind logic!", CSoundRender_Emitter::update, as part replay:hands slowed to x0.25). Every use of fTimeStarted
is a difference from the timer, so a start in the past before its zero is as good as any other: it is kept, logged
once. (OGSR's own fallback - start it now - would have played it from the top and stopped it early.)
  - xrSound/SoundRender_Emitter_FSM.cpp: the hard rewind's assert turned into a log line, the start kept.
"""
from pathlib import Path

ENG = Path(r"E:\github\OGSR-Engine\ogsr_engine")
MARK = "portal-mod E53e"


def patch(rel, edits):
    p = ENG / rel
    raw = p.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    s = raw.decode("utf-8-sig")
    if MARK in s:
        print("skip (already patched)", rel)
        return
    nl = "\r\n" if "\r\n" in s else "\n"
    for old, new in edits:
        old, new = old.replace("\n", nl), new.replace("\n", nl)
        n = s.count(old)
        if n != 1:
            raise SystemExit(f"{rel}: found {n} times: {old!r}")
        s = s.replace(old, new)
    p.write_bytes((b"\xef\xbb\xbf" if bom else b"") + s.encode("utf-8"))
    print("patched", rel)


OLD = """            if (fTimeStarted < 0.0f)
            {
                //Log("fTimer_Value = ", SoundRender->fTimer_Value);
                //Log("fTimeStarted = ", fTimeStarted);
                //Log("fRemainingTime = ", fRemainingTime);
                //Log("fPastTime = ", fPastTime);
                R_ASSERT2(fTimeStarted >= 0.0f, "Possible error in sound rewind logic! See log.");

                fTimeStarted = SoundRender->fTimer_Value;
                fTimeToPropagade = fTimeStarted;
            }
"""

NEW = """            // portal-mod E53e: a start before the timer's zero is a start in the past like any other - the E53 replay
            // rewinds a long sound at x0.25 (rewind / pitch) soon after the game is up. Every use of fTimeStarted is
            // a difference from the timer, so it is kept; the assert here was fatal.
            if (fTimeStarted < 0.0f)
            {
                static bool s_logged = false;
                if (!s_logged)
                {
                    s_logged = true;
                    Msg("~ [portal_mod] a sound rewound %.2f s at pitch %.2f with the timer at %.2f s: its start before the timer's zero kept",
                        fTimeToRewind, p_source.freq, SoundRender->fTimer_Value);
                }
            }
"""

if __name__ == "__main__":
    patch("xrSound/SoundRender_Emitter_FSM.cpp", [(OLD, NEW)])

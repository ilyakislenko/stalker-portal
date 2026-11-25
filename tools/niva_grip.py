"""The drivable Niva's wheel grip (pm_car.script, MODLOG 2026-11-24 "a car to drive").

A car's whole definition is its OGF's userdata, and the Niva's (physics\\vehicles\\niva\\veh_niva_u_01.ogf) is one line:
#include "models\\vehicles\\veh_niva_u_01.ltx" - resolved under $game_config$, so a loose file overrides the archive's.
This writes that file from the game's own (_vanilla/, tools/xrdb_unpack.py) with only the wheels' friction_factor
lowered, into _gen/gamedata (not in git: the game's file); tools/deploy.py installs it with the rest of _gen.

Why: with the game's grip (0.9 front, 1.0 rear) full lock at 13 m/s put the Niva on its side (lab take car_take_01) -
a car tips instead of sliding once mu > half its track / its centre of mass's height. 0.5 / 0.55 was ice (take 02);
0.7 / 0.75 turns ~96 deg in 2.5 s at 13.4 m/s and stays on its wheels (takes 03, 04). The front a little below the
rear: past the limit it slides wide instead of spinning.

python -I tools/niva_grip.py
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "_vanilla" / "config" / "models" / "vehicles" / "veh_niva_u_01.ltx"
DST = ROOT / "_gen" / "gamedata" / "config" / "models" / "vehicles" / "veh_niva_u_01.ltx"
GRIP = {"front_left_wheel": 0.7, "front_right_wheel": 0.7, "back_left_wheel": 0.75, "back_right_wheel": 0.75}

HEAD = """; portal-mod (tools/niva_grip.py): the game's own Niva definition, included by
; physics\\vehicles\\niva\\veh_niva_u_01.ogf's userdata, unchanged but for the wheels' grip (friction_factor; the game's
; 0.9 front / 1.0 rear rolled the drivable Niva over in full-lock turns). Only a car (CCar: scripts\\pm_car.script's)
; reads these sections; a physics prop with the Niva model ignores them.

"""


def main():
    text = SRC.read_bytes().decode("cp1251").replace("\r\n", "\n")
    for section, mu in GRIP.items():
        m = re.search(r"(?ms)^\[" + section + r"\]\n(.*?)(?=^\[|\Z)", text)
        if not m:
            raise SystemExit(f"{SRC}: no [{section}]")
        body, n = re.subn(r"(?m)^(friction_factor\s*=\s*)([0-9.]+)", lambda f: f"{f.group(1)}{mu}", m.group(1))
        if n != 1:
            raise SystemExit(f"{SRC}: [{section}] has {n} friction_factor lines")
        text = text[:m.start(1)] + body + text[m.end(1):]
    DST.parent.mkdir(parents=True, exist_ok=True)
    DST.write_text(HEAD + text, encoding="utf-8")  # deploy.py writes it to the game as cp1251
    print(f"{DST.relative_to(ROOT)}: " + ", ".join(f"{s} {mu}" for s, mu in GRIP.items()))


if __name__ == "__main__":
    main()

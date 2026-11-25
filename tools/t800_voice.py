"""Mole's thanks for the T-800 scene t800:agr_after (pm_t800.script: say("krot_thanks_1a" / "1b" / "2b")).

They are the game's own voice, so they are not in git: this cuts them from the user's install - the game's
sounds\\characters_voice\\scenario\\agroprom\\krot_thanks_1.ogg and _2.ogg, unpacked by tools/xrdb_unpack.py to
_vanilla/ - into _gen/gamedata; tools/deploy.py installs it with the rest of _gen.

The cuts sit in the pause between his sentences (the first, hand-made cuts matched these spans by cross-correlation,
0.998): 1a = krot_thanks_1 0-4.447 s ("Thanks, friend..."), 1b = krot_thanks_1 from 4.497 s, 2b = krot_thanks_2 from
4.497 s. Needs ffmpeg with libvorbis.

python -I tools/t800_voice.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GAME = Path(r"E:\Games\S.T.A.L.K.E.R. Shadow of Chernobyl")
FFMPEG = Path(r"E:\tools\um-local\universal-modder\ffmpeg\bin\ffmpeg.exe")
VOICE = "sounds\\characters_voice\\scenario\\agroprom\\"
SRC = ROOT / "_vanilla" / VOICE.replace("\\", "/")
DST = ROOT / "_gen" / "gamedata" / "sounds" / "portal_mod" / "t800"
CUTS = {  # name: (the game's file, start s, end s or None = to its end)
    "krot_thanks_1a": ("krot_thanks_1", 0.0, 4.447),
    "krot_thanks_1b": ("krot_thanks_1", 4.497, None),
    "krot_thanks_2b": ("krot_thanks_2", 4.497, None),
}
FADE = 0.01  # s at each end: no click at the cut


def main():
    need = sorted({src for src, _, _ in CUTS.values()})
    if not all((SRC / f"{n}.ogg").exists() for n in need):
        subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "xrdb_unpack.py"), str(GAME), str(ROOT / "_vanilla"),
                        "--only"] + [VOICE + n + ".ogg" for n in need], check=True)
    DST.mkdir(parents=True, exist_ok=True)
    for name, (src, a, b) in CUTS.items():
        span = ["-ss", f"{a:.3f}"] + (["-to", f"{b:.3f}"] if b is not None else [])
        dur = (b - a) if b is not None else None
        fades = f"afade=t=in:d={FADE}" + (f",afade=t=out:st={dur - FADE:.3f}:d={FADE}" if dur else ",areverse,"
                                         f"afade=t=in:d={FADE},areverse")
        subprocess.run([str(FFMPEG), "-v", "error", "-y", "-i", str(SRC / f"{src}.ogg")] + span +
                       ["-af", fades, "-ac", "1", "-ar", "44100", "-c:a", "libvorbis", "-q:a", "3", str(DST / f"{name}.ogg")],
                       check=True)
        print(DST / f"{name}.ogg")


if __name__ == "__main__":
    main()

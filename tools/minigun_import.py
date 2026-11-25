r"""Take the M134 minigun out of S.T.A.L.K.E.R.: Cut Weapons Restored v1.1 (Jacob_MP, ModDB) into _gen/gamedata.

  python -I tools/minigun_import.py "<extracted CWR>/1) SoC/gamedata"

Only the minigun's own files are copied (never the mod's configs, scripts, icon atlas or other weapons); the sections
are ours (config/portal_mod/portal_mod.ltx: wpn_m134, wpn_m134_hud, ammo_m134). _gen is never committed: the model is
a third-party asset. Where it came from (for the video's credits): the model's folder in CWR is olr\m_134 - Oblivion
Lost Remake 2.5 (boredgunner); CWR's readme credits OLR 2.5 among its sources; the M134 itself was planned for SoC and
cut (its textures wpn\wpn_m134*.dds are still in the game's gamedata.db8, the mesh is not).
  meshes  : weapons\cut_wpns_restored\olr\m_134\{wpn_m_134, wpn_m_134_hud, ammo_m134}.ogf -> portal_mod\m134\{wpn_m134, wpn_m134_hud, ammo_m134}.ogf
  textures: wpn\wpn_m134 (world), wpn\wpn_m134a (hud), wpn\wpn_m134_bump(#), wpn\m134ammo - same paths (the meshes name them)
  sounds  : weapons\minigun_{shot,draw,holster,reload}.ogg -> portal_mod\m134\
The source is a downloaded archive: this script only reads bytes and copies files (run with python -I).
Then tools/minigun_spin_ogf.py: the world model with spinning barrels (wpn_m134_spin.ogf, the section's visual).
"""
import hashlib
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GEN = ROOT / "_gen" / "gamedata"

FILES = [
    ("meshes/weapons/cut_wpns_restored/olr/m_134/wpn_m_134.ogf", "meshes/portal_mod/m134/wpn_m134.ogf"),
    ("meshes/weapons/cut_wpns_restored/olr/m_134/wpn_m_134_hud.ogf", "meshes/portal_mod/m134/wpn_m134_hud.ogf"),
    ("meshes/weapons/cut_wpns_restored/olr/m_134/ammo_m134.ogf", "meshes/portal_mod/m134/ammo_m134.ogf"),
    ("textures/wpn/wpn_m134.dds", "textures/wpn/wpn_m134.dds"),
    ("textures/wpn/wpn_m134a.dds", "textures/wpn/wpn_m134a.dds"),
    ("textures/wpn/wpn_m134_bump.dds", "textures/wpn/wpn_m134_bump.dds"),
    ("textures/wpn/wpn_m134_bump#.dds", "textures/wpn/wpn_m134_bump#.dds"),
    ("textures/wpn/m134ammo.dds", "textures/wpn/m134ammo.dds"),
    ("sounds/weapons/minigun_shot.ogg", "sounds/portal_mod/m134/minigun_shot.ogg"),
    ("sounds/weapons/minigun_draw.ogg", "sounds/portal_mod/m134/minigun_draw.ogg"),
    ("sounds/weapons/minigun_holster.ogg", "sounds/portal_mod/m134/minigun_holster.ogg"),
    ("sounds/weapons/minigun_reload.ogg", "sounds/portal_mod/m134/minigun_reload.ogg"),
]

MAGIC = {".ogf": None, ".dds": b"DDS ", ".ogg": b"OggS"}


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    src = Path(sys.argv[1])
    for a, b in FILES:
        s = src / a
        data = s.read_bytes()
        m = MAGIC[s.suffix]
        if m and not data.startswith(m):
            sys.exit(f"{a}: not a {s.suffix} file (starts {data[:4]!r})")
        d = GEN / b
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(s, d)
        print(f"{len(data):9d}  {hashlib.md5(data).hexdigest()}  {a} -> _gen/gamedata/{b}")


if __name__ == "__main__":
    main()

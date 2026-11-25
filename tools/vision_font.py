r"""The machine vision's font atlas (engine E76): the same faces as the After Effects HUD (hud_takedown.py: Consolas Bold
for the big lines, labels and tags, Consolas for the small ones), rendered at the HUD's own pixel sizes at 1080p into one
texture, cp1251 (the game's own text) in 16 x 14 grids from code 32, plus a white block for bars and lines.
Writes (from the user's own Windows fonts, not kept in git):
  _gen/gamedata/textures/portal_mod/pm_vision_font.dds   1024 x 1024 BGRA, white with the glyphs' coverage in alpha
  _gen/gamedata/config/portal_mod/pm_vision_font.ltx     the grids: x, y, cell w, cell h, advance, ascent per size
Usage: python tools/vision_font.py [--preview out.png]
"""
import argparse
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from make_icons import write_dds_bgra  # noqa: E402

ROOT = HERE.parent
TEX = ROOT / "_gen" / "gamedata" / "textures" / "portal_mod" / "pm_vision_font.dds"
LTX = ROOT / "_gen" / "gamedata" / "config" / "portal_mod" / "pm_vision_font.ltx"
FONTS = "C:/Windows/Fonts/"
# name, face, px (the AE HUD's: F_HUGE 44, F_BIG 30, F_LBL 21, F_TAG 16 bold, F_SM 15 regular)
SIZES = [("huge", "consolab.ttf", 44), ("big", "consolab.ttf", 30), ("lbl", "consolab.ttf", 21),
         ("tag", "consolab.ttf", 16), ("sm", "consola.ttf", 15)]
W = H = 1024
COLS, ROWS = 16, 14  # codes 32..255


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    atlas = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    lines = ["; portal-mod E76: the machine vision's font atlas (tools/vision_font.py). Per size: x, y of its grid, cell w,",
             "; cell h, advance, ascent (px). Code c (32..255, cp1251) at x + ((c-32) % 16) * w, y + ((c-32) / 16) * h; the glyph's",
             "; pen is the cell's corner + (1, 1).", "[pm_vision_font]", "size = %d, %d" % (W, H)]
    x0, y0, shelf = 0, 0, 0
    for name, face, px in SIZES:
        f = ImageFont.truetype(FONTS + face, px)
        adv = f.getlength("M")
        asc, desc = f.getmetrics()
        cw, ch = int(math.ceil(adv)) + 2, asc + desc + 2
        gw, gh = cw * COLS, ch * ROWS
        if x0 + gw > W:
            x0, y0, shelf = 0, y0 + shelf + 2, 0
        if y0 + gh > H - 16:
            raise SystemExit("atlas full at " + name)
        d = ImageDraw.Draw(atlas)
        for code in range(32, 256):
            try:
                ch_s = bytes([code]).decode("cp1251")
            except UnicodeDecodeError:
                continue
            i = code - 32
            cx, cy = x0 + (i % COLS) * cw, y0 + (i // COLS) * ch
            d.text((cx + 1, cy + 1), ch_s, font=f, fill=(255, 255, 255, 255))
        lines.append("%s = %d, %d, %d, %d, %.3f, %d" % (name, x0, y0, cw, ch, adv, asc))
        x0 += gw + 2
        shelf = max(shelf, gh)
    # the white block for bars and lines (8 x 8, bottom right)
    for yy in range(H - 8, H):
        for xx in range(W - 8, W):
            atlas.putpixel((xx, yy), (255, 255, 255, 255))
    lines.append("white = %d, %d" % (W - 4, H - 4))
    write_dds_bgra(atlas, TEX)
    LTX.parent.mkdir(parents=True, exist_ok=True)
    LTX.write_text("\n".join(lines) + "\n", encoding="cp1251")
    print("wrote", TEX, LTX)
    if a.preview:
        bg = Image.new("RGBA", atlas.size, (60, 0, 0, 255))
        bg.alpha_composite(atlas)
        bg.save(a.preview)
        print("preview", a.preview)


if __name__ == "__main__":
    main()

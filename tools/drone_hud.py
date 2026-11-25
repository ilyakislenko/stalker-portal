"""Textures for the drone's picture in picture (scripts/pm_drone.script), drawn here - no outside assets.
  python tools/drone_hud.py        (Pillow; the universal-modder venv's python has it)
  out: _gen/gamedata/textures/portal_mod/
       pm_white.dds        8x8 white: tinted boxes (the screen's backing, the status bar)
       pm_drone_frame.dds  512x384 overlay over the video: corner brackets, a centre reticle, edge ticks, faint scan lines
       pm_drone_noise.dds  256x256 grey noise: the feed before its first picture and on a lost signal
"""
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from make_icons import write_dds_bgra  # noqa: E402

OUT = ROOT / "_gen" / "gamedata" / "textures" / "portal_mod"


def frame():
    W, H = 512, 384
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for y in range(0, H, 3):  # scan lines
        d.line([(0, y), (W, y)], fill=(0, 0, 0, 34))
    white = (255, 255, 255, 235)
    m, L, t = 14, 46, 3  # margin, bracket length, thickness
    for x0, y0, sx, sy in ((m, m, 1, 1), (W - m, m, -1, 1), (m, H - m, 1, -1), (W - m, H - m, -1, -1)):
        d.rectangle([min(x0, x0 + sx * L), min(y0, y0 + sy * t), max(x0, x0 + sx * L), max(y0, y0 + sy * t)], fill=white)
        d.rectangle([min(x0, x0 + sx * t), min(y0, y0 + sy * L), max(x0, x0 + sx * t), max(y0, y0 + sy * L)], fill=white)
    cx, cy = W // 2, H // 2
    g, a = 10, 26  # reticle gap and arm
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        x1, y1, x2, y2 = cx + dx * g, cy + dy * g, cx + dx * (g + a), cy + dy * (g + a)
        d.rectangle([min(x1, x2) - (dy != 0), min(y1, y2) - (dx != 0), max(x1, x2) + (dy != 0), max(y1, y2) + (dx != 0)],
                    fill=white)
    d.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=white)
    for k in range(1, 8):  # ticks along the top and the left edge
        x = k * W // 8
        d.line([(x, 2), (x, 9 if k % 2 else 14)], fill=(255, 255, 255, 150), width=2)
        y = k * H // 8
        d.line([(2, y), (9 if k % 2 else 14, y)], fill=(255, 255, 255, 150), width=2)
    return img


def noise():
    random.seed(45)
    img = Image.new("RGBA", (256, 256))
    px = img.load()
    for y in range(256):
        band = random.randint(-30, 30) if random.random() < 0.08 else 0
        for x in range(256):
            v = max(0, min(255, random.randint(30, 200) + band))
            px[x, y] = (v, v, v, 255)
    return img


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    write_dds_bgra(Image.new("RGBA", (8, 8), (255, 255, 255, 255)), OUT / "pm_white.dds")
    write_dds_bgra(frame(), OUT / "pm_drone_frame.dds")
    write_dds_bgra(noise(), OUT / "pm_drone_noise.dds")
    frame().save(OUT.parent.parent.parent / "drone_frame_preview.png")  # _gen/
    print("wrote", OUT / "pm_white.dds", OUT / "pm_drone_frame.dds", OUT / "pm_drone_noise.dds")


if __name__ == "__main__":
    main()

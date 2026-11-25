"""The T-800's boot sequence text for the reboot instead of death (engine E74, scripts\\pm_reboot.script).

Every line the HUD types is drawn once here in Consolas Bold (the user's T-800 HUD font in the series' After Effects
plates), pale with a red glow, into one atlas; the script reveals a line a character at a time (the font is monospaced:
one advance per character) by widening its static and its texture rect. Digits and a few signs come as glyph strips for
the live numbers (charges, the recharge's countdown, the load, a contact's distance); a white block for bars, the
cursor and the corners.

  _gen/gamedata/textures/portal_mod/pm_reboot_text.dds   the atlas (A8R8G8B8)
  _gen/gamedata/scripts/pm_reboot_atlas.script           where each line and glyph is (pixels of the atlas; the
                                                         layout is in 1920x1080 design pixels, 1 atlas px = 1 px)
python tools/reboot_hud.py   (plain python: Pillow is in the user site) [--preview out.png]
"""
import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from make_icons import write_dds_bgra  # noqa: E402

OUT_TEX = ROOT / "_gen" / "gamedata" / "textures" / "portal_mod" / "pm_reboot_text.dds"
OUT_LUA = ROOT / "_gen" / "gamedata" / "scripts" / "pm_reboot_atlas.script"
FONT = "C:/Windows/Fonts/consolab.ttf"
SIZES = {"S": 22, "M": 27, "L": 52}
TEXT = (255, 238, 228)
GLOW = (255, 34, 14)
PAD = 7  # px round a line for the glow
W = 2048
DOTS = 30  # the diagnostics' label column, dots included (monospaced)


def diag(label):
    return (label + " ").ljust(DOTS, ".")


# id: (text, size). Russian like the series' plates (ЗАПАС ЭНЕРГИИ ПОПОЛНЕН, ОШИБКА СВЕРКИ); the BIOS header in English.
LINES = {
    # the fall
    "crit": ("КРИТИЧЕСКИЙ УРОН", "L"),
    "power": ("ОТКАЗ ПИТАНИЯ", "M"),
    # black: the BIOS
    "bios1": ("CYBERDYNE SYSTEMS  СЕРИЯ T-800  МОДЕЛЬ 101", "M"),
    "bios2": ("БАЗОВАЯ СИСТЕМА ВВОДА-ВЫВОДА  ВЕРСИЯ 8.12", "S"),
    "bios3": ("АВАРИЙНОЕ ОТКЛЮЧЕНИЕ: КРИТИЧЕСКИЙ УРОН КОРПУСА", "S"),
    "bios4": ("ЗАПУСК С РЕЗЕРВНОГО КОНТУРА ПИТАНИЯ", "S"),
    # the vision back: the diagnostics, then their verdicts
    "d1": (diag("НЕЙРОПРОЦЕССОР"), "S"), "d1s": ("ОК", "S"),
    "d2": (diag("ПАМЯТЬ"), "S"), "d2s": ("ОК", "S"),
    "d3": (diag("ЭНЕРГОЯЧЕЙКА"), "S"), "d3s": ("РЕЗЕРВ", "S"),
    "d4": (diag("СЕРВОПРИВОДЫ"), "S"), "d4s": ("31 ИЗ 32", "S"),
    "d5": (diag("ГИДРАВЛИКА"), "S"), "d5s": ("ДАВЛЕНИЕ 74%", "S"),
    "d6": (diag("ОПТИКА"), "S"), "d6s": ("КАЛИБРОВКА", "S"), "d6ok": ("ОК        ", "S"),
    "d7": (diag("БРОНЯ"), "S"), "d7s": ("ПРОБОИНЫ ЛОКАЛИЗОВАНЫ", "S"),
    "d8": (diag("БОЕВАЯ ЗАДАЧА"), "S"), "d8s": ("НЕ ВЫПОЛНЕНА", "S"),
    "boot": ("ЗАГРУЗКА", "S"),
    "contact": ("КОНТАКТ", "S"),
    "dist": ("ДИСТ.", "S"),
    # getting up
    "restored": ("СИСТЕМА ВОССТАНОВЛЕНА", "L"),
    "resume": ("ПРОДОЛЖЕНИЕ БОЕВОЙ ЗАДАЧИ", "M"),
    # the reserve
    "res_n": ("РЕЗЕРВ ПЕРЕЗАГРУЗОК:", "S"),
    "res_empty": ("РЕЗЕРВНЫЙ КОНТУР ИЗРАСХОДОВАН", "S"),
    "res_t": ("ВОССТАНОВЛЕНИЕ КОНТУРА:", "S"),
}
GLYPHS = "0123456789:%/.-М"


def font(size):
    return ImageFont.truetype(FONT, SIZES[size])


def advance(size):
    f = font(size)
    return f.getlength("0")


def render(text, size):
    """a line's image: the text with its glow, PAD round it; and the advance of a character"""
    f = font(size)
    adv = f.getlength("0")
    asc, desc = f.getmetrics()
    w = int(round(adv * len(text))) + 2 * PAD
    h = asc + desc + 2 * PAD
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).text((PAD, PAD), text, font=f, fill=255)
    glow = mask.filter(ImageFilter.GaussianBlur(3.2))
    glow2 = mask.filter(ImageFilter.GaussianBlur(1.2))
    ga = glow.point(lambda v: min(255, int(v * 1.25)))
    g2 = glow2.point(lambda v: min(255, int(v * 0.9)))
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for col, alpha in ((GLOW, ga), (GLOW, g2), (TEXT, mask)):
        img.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", (w, h), col).split(), alpha)))
    return img, adv


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    items = []  # (key, img, adv, nchars)
    for key, (text, size) in LINES.items():
        img, adv = render(text, size)
        items.append((key, img, adv, len(text)))
    for size in ("S", "M"):
        f = font(size)
        adv = f.getlength("0")
        for ch in GLYPHS:
            img, _ = render(ch, size)
            items.append((f"g{size}_{ch}", img, adv, 1))
    # shelf packing, tallest first
    order = sorted(items, key=lambda it: -it[1].size[1])
    x = y = shelf = 0
    place = {}
    for key, img, adv, n in order:
        w, h = img.size
        if x + w > W:
            x, y, shelf = 0, y + shelf, 0
        place[key] = (x, y, w, h, adv, n)
        x += w
        shelf = max(shelf, h)
    white = (x + 2, y, 8, 8)
    if white[0] + 8 > W:
        y += shelf
        white = (0, y, 8, 8)
        shelf = 8
    H = 1
    while H < y + shelf:
        H *= 2
    atlas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for key, img, adv, n in items:
        px, py = place[key][:2]
        atlas.alpha_composite(img, (px, py))
    atlas.paste((255, 255, 255, 255), (white[0], white[1], white[0] + 8, white[1] + 8))
    write_dds_bgra(atlas, OUT_TEX)
    print("wrote", OUT_TEX, atlas.size)

    lines = ["-- made by tools/reboot_hud.py: where the reboot's lines and glyphs are in textures\\portal_mod\\pm_reboot_text",
             "-- (atlas px: x, y, w, h of the whole image with its glow pad; adv = px a character; n = characters)",
             f"TEX = \"portal_mod\\\\pm_reboot_text\"", f"PAD = {PAD}", f"SIZE = {{ {W}, {H} }}",
             f"WHITE = {{ {white[0] + 2}, {white[1] + 2}, 4, 4 }}",
             f"ADV = {{ S = {advance('S'):.3f}, M = {advance('M'):.3f}, L = {advance('L'):.3f} }}",
             "LINES = {"]
    for key in LINES:
        px, py, w, h, adv, n = place[key]
        lines.append(f"\t{key} = {{ {px}, {py}, {w}, {h}, {adv:.3f}, {n} }},")
    lines.append("}")
    lines.append(f"GLYPH_SET = \"{GLYPHS}\"")
    lines.append("GLYPHS = { S = {}, M = {} }")
    for size in ("S", "M"):
        for i, ch in enumerate(GLYPHS):
            px, py, w, h, adv, n = place[f"g{size}_{ch}"]
            lines.append(f"GLYPHS.{size}[{i + 1}] = {{ {px}, {py}, {w}, {h}, {adv:.3f} }}")
    OUT_LUA.parent.mkdir(parents=True, exist_ok=True)
    OUT_LUA.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))  # UTF-8 like every source: deploy.py writes cp1251
    print("wrote", OUT_LUA)
    if a.preview:
        bg = Image.new("RGBA", atlas.size, (60, 8, 6, 255))
        bg.alpha_composite(atlas)
        bg.convert("RGB").save(a.preview)
        print("preview", a.preview)


if __name__ == "__main__":
    main()

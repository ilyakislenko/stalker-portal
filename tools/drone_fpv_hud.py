"""The drone's FPV display (flown by hand, scripts/pm_drone_fpv.script), designed and rendered in After Effects.

User, 2026-11-24: «А можно добавить красивый интерфейс, когда смотришь от лица дрона. Например, можно сделать супер
круто в After Effects. Там зарядку, метраж и прочие штуки. А потом перенести это в игру и подцепить к реальным данным».
Here the layout is data; a generated ExtendScript draws it in AE (shape and text layers, a soft dark halo and a glow
on each sheet), aerender renders one frame of each sheet with alpha, ffmpeg pulls it out, and it becomes DDS textures.
In the game the static frame covers the screen and the live parts are built from the other sheets: digits and words
from the glyph atlas, the compass / speed / height tapes scrolled by their values, dots for a world-locked horizon.

  python -I tools/drone_fpv_hud.py [--no-ae]     (Pillow; --no-ae reuses the last renders in _gen/fpv_hud)
  out: _gen/gamedata/textures/portal_mod/pm_fpv_frame.dds    1920x1080 the frame (corners, panels, labels, reticle)
       _gen/gamedata/textures/portal_mod/pm_fpv_glyphs.dds   1024x640 digits (two sizes), words, sprites (white)
       _gen/gamedata/textures/portal_mod/pm_fpv_compass.dds  2880x58  heading tape, 6 px a degree, -60..420 deg
       _gen/gamedata/textures/portal_mod/pm_fpv_speed.dds    100x1240 speed tape, 4 px a km/h, -20..240
       _gen/gamedata/textures/portal_mod/pm_fpv_alt.dds      100x1960 height tape, 4 px a metre, -20..420
       _gen/gamedata/scripts/pm_fpv_atlas.script             where each glyph / word / sprite is (measured)
       _gen/fpv_hud/                                         the AE project, its JSX, the renders, previews
"""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from make_icons import write_dds_bgra  # noqa: E402

WORK = ROOT / "_gen" / "fpv_hud"
TEX = ROOT / "_gen" / "gamedata" / "textures" / "portal_mod"
ATLAS_LUA = ROOT / "_gen" / "gamedata" / "scripts" / "pm_fpv_atlas.script"
AE_EXEC = r"E:\видео\_библиотека эффектов\common\ae_exec.ps1"
AERENDER = r"C:\Program Files\Adobe\Adobe After Effects 2027\Support Files\aerender.exe"
FFMPEG = r"E:\tools\um-local\universal-modder\ffmpeg\bin\ffmpeg.exe"

C1 = [0.80, 0.97, 1.0]       # the HUD's lines: pale cyan
ACC = [0.35, 0.86, 1.0]      # accents
WHITE = [1.0, 1.0, 1.0]
BLACK = [0.0, 0.0, 0.0]

# glyph atlas (white; tinted in the game)
BIG = "0123456789.-:%+°"
BIG_CELL = (48, 80)
SMALL = "0123456789.-:%+°мВNE"
SMALL_CELL = (30, 48)
SMALL_Y = 80
WORDS = [("acro", "АКРО"), ("horizon", "ГОРИЗОНТ"), ("hover", "ЗАВИС"), ("fly", "ПОЛЁТ"), ("launch", "ВЗЛЁТ"),
         ("land", "ПОСАДКА"), ("recall", "ВОЗВРАТ"), ("landed", "НА ЗЕМЛЕ"), ("lowbat", "НИЗКИЙ ЗАРЯД"),
         ("critbat", "АВАРИЙНАЯ ПОСАДКА"), ("weak", "СЛАБЫЙ СИГНАЛ"), ("lost", "НЕТ СИГНАЛА"), ("failsafe", "ФЕЙЛСЕЙФ"),
         ("empty", "БАТАРЕЯ ПУСТА"), ("normal", "НОРМАЛ")]
WORD_Y, WORD_H, WORD_W = 128, 48, 512
SPRITE_Y, SPRITE = 512, 64
SPRITES = ["dot", "arrow", "rec", "dot_big"]
ATLAS_W, ATLAS_H = 1024, 640


def arc(cx, cy, r, a0, a1, n=24):
    return [[cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))]
            for k in range(n + 1)]


def rect(x0, y0, x1, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]


def P(pts, stroke=0.0, color=C1, closed=False, fill=None, fill_op=100, stroke_op=100):
    return {"pts": pts, "w": stroke, "c": color, "closed": closed, "f": fill, "fo": fill_op, "so": stroke_op}


def T(text, x, y, size, j="l", color=C1, op=100, tr=0, bold=False):
    return {"t": text, "x": x, "y": y, "s": size, "j": j, "c": color, "op": op, "tr": tr, "b": bold}


# --------------------------------------------------------------------------------------------- the frame (1920x1080)
def frame_sheet():
    paths, texts = [], []
    panel = dict(fill=BLACK, fill_op=34, stroke=1.5, stroke_op=55, closed=True)
    # corner brackets
    m, L = 48, 92
    for x0, y0, sx, sy in ((m, m, 1, 1), (1920 - m, m, -1, 1), (m, 1080 - m, 1, -1), (1920 - m, 1080 - m, -1, -1)):
        paths.append(P([[x0 + sx * L, y0], [x0, y0], [x0, y0 + sy * L]], 3.0))
        paths.append(P([[x0 + sx * 14, y0 + sy * 14], [x0 + sx * 30, y0 + sy * 14]], 2.0, stroke_op=70))
    # the compass: a panel, a caret, the heading box (the PiP of the player's eyes is top right: x >= 1223)
    paths.append(P(rect(700, 34, 1220, 92), **panel))
    paths.append(P([[950, 108], [960, 95], [970, 108]], 0, closed=True, fill=C1))
    paths.append(P(rect(905, 112, 1015, 154), 2.0, closed=True, fill=BLACK, fill_op=55))
    # the speed tape (left) and the height tape (right), their pointers at the horizon line of the panels
    for cx, side in ((300, 1), (1620, -1)):
        paths.append(P(rect(cx - 50, 400, cx + 50, 760), **panel))
        x_in, x_tip = cx - side * 68, cx + side * 62
        paths.append(P([[x_in, 556], [cx + side * 38, 556], [x_tip, 580], [cx + side * 38, 604], [x_in, 604]], 2.0,
                       closed=True, fill=BLACK, fill_op=72))
    texts += [T("СКОР", 300, 388, 24, "c", tr=120), T("КМ/Ч", 300, 790, 19, "c", op=75, tr=80),
              T("ВЫС", 1620, 388, 24, "c", tr=120), T("М", 1620, 790, 19, "c", op=75),
              T("ВЕРТ  М/С", 1620, 836, 17, "c", op=75, tr=60)]
    # the battery (bottom left)
    paths.append(P(rect(70, 905, 520, 1015), **panel))
    texts.append(T("БАТАРЕЯ", 92, 934, 19, tr=120, op=85))
    paths.append(P(rect(92, 950, 232, 996), 2.5, closed=True))
    paths.append(P(rect(232, 962, 242, 984), 0, closed=True, fill=C1))
    texts.append(T("В", 488, 994, 24, op=80))
    # the link and home (bottom right)
    paths.append(P(rect(1400, 905, 1850, 1015), **panel))
    texts += [T("СВЯЗЬ", 1420, 934, 19, tr=120, op=85), T("ДОМ", 1640, 934, 19, tr=120, op=85)]
    for k in range(5):
        x = 1424 + k * 22
        paths.append(P(rect(x, 1000 - (12 + k * 8), x + 14, 1000), 1.5, closed=True, stroke_op=60))
    # the throttle (bottom centre)
    texts.append(T("ГАЗ", 786, 1010, 20, "r", tr=100, op=85))
    paths.append(P(rect(800, 996, 1120, 1010), 1.5, closed=True, stroke_op=70))
    for k in range(1, 4):
        x = 800 + k * 80
        paths.append(P([[x, 990], [x, 996]], 1.5, stroke_op=60))
    # top left: the name, the link, the mode (word), the recording and the flight time, the coordinates
    texts += [T("ДРОН-1", 90, 86, 32, tr=140, bold=True), T("FPV  5.8 ГГЦ  КАНАЛ 5", 92, 112, 16, op=65, tr=80),
              T("ЗАП", 122, 206, 22, tr=80, color=[1.0, 0.45, 0.4]), T("GPS", 92, 246, 16, op=65, tr=80)]
    paths.append(P([[90, 124], [330, 124]], 1.2, stroke_op=45))
    # the centre: a broken ring, side ticks, a dot
    for a in (15, 105, 195, 285):
        paths.append(P(arc(960, 540, 24, a, a + 60), 2.2))
    paths += [P([[892, 540], [926, 540]], 2.2), P([[994, 540], [1028, 540]], 2.2), P([[960, 506], [960, 514]], 2.0)]
    paths.append(P(arc(960, 540, 2.6, 0, 360, 12), 0, closed=True, fill=C1))
    return {"name": "frame", "w": 1920, "h": 1080, "paths": paths, "texts": texts, "glow": [45, 14, 1.1],
            "halo": [0, 9], "vignette": True}


# ------------------------------------------------------------------------------------------ the glyph atlas (white)
def glyph_sheet():
    texts, paths = [], []
    bw, bh = BIG_CELL
    for i, ch in enumerate(BIG):
        texts.append(T(ch, i * bw + bw / 2, bh * 0.80, 64, "c", WHITE, bold=True))
    sw, sh = SMALL_CELL
    for i, ch in enumerate(SMALL):
        texts.append(T(ch, i * sw + sw / 2, SMALL_Y + sh * 0.80, 38, "c", WHITE, bold=True))
    for i, (_, word) in enumerate(WORDS):
        col, row = i % 2, i // 2
        texts.append(T(word, col * WORD_W + 8, WORD_Y + row * WORD_H + 36, 34, "l", WHITE, tr=110, bold=True))
    cx = lambda k: k * SPRITE + SPRITE / 2  # noqa: E731
    cy = SPRITE_Y + SPRITE / 2
    paths.append(P(arc(cx(0), cy, 3.2, 0, 360, 12), 0, closed=True, fill=WHITE))                   # dot
    paths.append(P([[cx(1), cy - 20], [cx(1) + 14, cy + 16], [cx(1), cy + 8], [cx(1) - 14, cy + 16]], 0, closed=True,
                   fill=WHITE))                                                                       # arrow (up)
    paths.append(P(arc(cx(2), cy, 10, 0, 360, 24), 0, closed=True, fill=WHITE))                     # rec
    paths.append(P(arc(cx(3), cy, 5.5, 0, 360, 16), 0, closed=True, fill=WHITE))                    # big dot
    return {"name": "glyphs", "w": ATLAS_W, "h": ATLAS_H, "paths": paths, "texts": texts, "glow": [55, 5, 0.8],
            "halo": [0, 4], "vignette": False}


# --------------------------------------------------------------------------------------------------------- the tapes
LETTERS = {0: "С", 45: "СВ", 90: "В", 135: "ЮВ", 180: "Ю", 225: "ЮЗ", 270: "З", 315: "СЗ"}


def compass_sheet():
    paths, texts = [], []
    for d in range(-60, 421, 5):
        x = (d + 60) * 6
        major = d % 15 == 0
        paths.append(P([[x, 58], [x, 58 - (16 if major else 8)]], 2.0 if major else 1.4, WHITE))
        dd = d % 360
        if dd in LETTERS:
            card = dd % 90 == 0
            texts.append(T(LETTERS[dd], x, 30, 26 if card else 19, "c", WHITE, bold=card))
        elif dd % 30 == 0:
            texts.append(T(str(dd), x, 28, 15, "c", WHITE, op=75))
    return {"name": "compass", "w": 2880, "h": 58, "paths": paths, "texts": texts, "glow": [55, 5, 0.8],
            "halo": [0, 4], "vignette": False}


def tape_sheet(name, lo, hi, minor, major, label, ticks_right, height):
    paths, texts = [], []
    for v in range(lo, hi + 1, minor):
        y = (hi - v) * 4 + 100
        big = v % major == 0
        ln = 26 if big else 12
        if ticks_right:
            paths.append(P([[100, y], [100 - ln, y]], 2.0 if big else 1.4, WHITE))
        else:
            paths.append(P([[0, y], [ln, y]], 2.0 if big else 1.4, WHITE))
        if v % label == 0:
            texts.append(T(str(v), 62 if ticks_right else 38, y + 8, 22, "r" if ticks_right else "l", WHITE))
    return {"name": name, "w": 100, "h": height, "paths": paths, "texts": texts, "glow": [55, 5, 0.8],
            "halo": [0, 4], "vignette": False}


SHEETS = [frame_sheet(), glyph_sheet(), compass_sheet(),
          tape_sheet("speed", -20, 240, 5, 10, 20, True, 1240),
          tape_sheet("alt", -20, 420, 2, 10, 10, False, 1960)]

JSX = r"""
var SHEETS = %(sheets)s;
var OUT = "%(aep)s";
function fail(msg) { app.project.save(new File(OUT.replace(/[^\\\/]+$/, "") + "_ERROR_" + msg.replace(/[^A-Za-z0-9 _.-]/g, "_").substr(0, 120) + ".aep")); app.quit(); }
function pickFont(bold) {
  var tries = bold ? [["Bahnschrift", "SemiBold Condensed"], ["Bahnschrift", "Bold Condensed"], ["Bahnschrift", "SemiBold"], ["Bahnschrift", "Bold"]]
                   : [["Bahnschrift", "Condensed"], ["Bahnschrift", "SemiLight Condensed"], ["Bahnschrift", "Regular"]];
  try {
    for (var i = 0; i < tries.length; i++) {
      var f = app.fonts.getFontsByFamilyNameAndStyleName(tries[i][0], tries[i][1]);
      if (f && f.length) return f[0].postScriptName;
    }
  } catch (e) {}
  return bold ? "Bahnschrift-SemiBoldCondensed" : "Bahnschrift-Condensed";
}
var FONT = pickFont(false), FONT_B = pickFont(true);
function addPath(comp, o) {
  var l = comp.layers.addShape();
  l.property("ADBE Transform Group").property("ADBE Position").setValue([0, 0]);
  var vecs = l.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group").property("ADBE Vectors Group");
  var sh = new Shape(); sh.vertices = o.pts; sh.closed = o.closed;
  vecs.addProperty("ADBE Vector Shape - Group").property("ADBE Vector Shape").setValue(sh);
  if (o.f) { var f = vecs.addProperty("ADBE Vector Graphic - Fill"); f.property("ADBE Vector Fill Color").setValue(o.f); f.property("ADBE Vector Fill Opacity").setValue(o.fo); }
  if (o.w > 0) { var s = vecs.addProperty("ADBE Vector Graphic - Stroke"); s.property("ADBE Vector Stroke Color").setValue(o.c);
    s.property("ADBE Vector Stroke Width").setValue(o.w); s.property("ADBE Vector Stroke Opacity").setValue(o.so);
    try { s.property("ADBE Vector Stroke Line Cap").setValue(2); s.property("ADBE Vector Stroke Line Join").setValue(2); } catch (e) {} }
}
function addText(comp, o) {
  var l = comp.layers.addText(o.t);
  var p = l.property("ADBE Text Properties").property("ADBE Text Document");
  var d = p.value;
  try { d.resetCharStyle(); d.resetParagraphStyle(); } catch (e) {}
  d.font = o.b ? FONT_B : FONT; d.fontSize = o.s; d.applyFill = true; d.fillColor = o.c; d.applyStroke = false; d.tracking = o.tr;
  d.justification = o.j == "c" ? ParagraphJustification.CENTER_JUSTIFY : (o.j == "r" ? ParagraphJustification.RIGHT_JUSTIFY : ParagraphJustification.LEFT_JUSTIFY);
  p.setValue(d);
  l.property("ADBE Transform Group").property("ADBE Position").setValue([o.x, o.y]);
  l.property("ADBE Transform Group").property("ADBE Opacity").setValue(o.op);
}
function setIdx(fx, i, v) { try { fx.property(i).setValue(v); } catch (e) {} }
try {
  app.beginSuppressDialogs();
  app.newProject();
  var P = app.project;
  for (var k = 0; k < SHEETS.length; k++) {
    var S = SHEETS[k];
    var art = P.items.addComp(S.name + "_art", S.w, S.h, 1, 1, 30);
    var i;
    for (i = 0; i < S.paths.length; i++) addPath(art, S.paths[i]);
    for (i = 0; i < S.texts.length; i++) addText(art, S.texts[i]);
    var out = P.items.addComp(S.name, S.w, S.h, 1, 1, 30);
    if (S.vignette) {
      var v = out.layers.addSolid([0, 0, 0], "vignette", S.w, S.h, 1, 1);
      var m = v.property("ADBE Mask Parade").addProperty("ADBE Mask Atom");
      var ms = new Shape(); var W = S.w, H = S.h, kx = W * 0.62, ky = H * 0.66;
      ms.vertices = [[W / 2, H / 2 - ky], [W / 2 + kx, H / 2], [W / 2, H / 2 + ky], [W / 2 - kx, H / 2]];
      ms.inTangents = [[-kx * 0.55, 0], [0, -ky * 0.55], [kx * 0.55, 0], [0, ky * 0.55]];
      ms.outTangents = [[kx * 0.55, 0], [0, ky * 0.55], [-kx * 0.55, 0], [0, -ky * 0.55]];
      ms.closed = true;
      m.property("ADBE Mask Shape").setValue(ms);
      m.inverted = true;
      m.property("ADBE Mask Feather").setValue([380, 380]);
      v.property("ADBE Transform Group").property("ADBE Opacity").setValue(42);
    }
    var L = out.layers.add(art);
    var fx = L.property("ADBE Effect Parade");
    var ds = fx.addProperty("ADBE Drop Shadow");  // a soft dark halo: readable over a bright sky
    setIdx(ds, 2, 0.62 * 255); setIdx(ds, 4, S.halo[0]); setIdx(ds, 5, S.halo[1]);
    var g = fx.addProperty("ADBE Glo2");
    setIdx(g, 2, S.glow[0]); setIdx(g, 3, S.glow[1]); setIdx(g, 4, S.glow[2]);
    P.renderQueue.items.add(out);
  }
  P.save(new File(OUT));
  app.project.close(CloseOptions.DO_NOT_SAVE_CHANGES);
  app.quit();
} catch (e) { fail("line " + e.line + " " + e.toString()); }
"""


def build_ae():
    WORK.mkdir(parents=True, exist_ok=True)
    aep = WORK / "fpv_hud.aep"
    jsx = WORK / "build.jsx"
    jsx.write_text(JSX % {"sheets": json.dumps(SHEETS, ensure_ascii=False), "aep": str(aep).replace("\\", "\\\\")},
                   encoding="utf-8")
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", AE_EXEC, str(jsx), str(aep), "300"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(r.stdout[-1500:], r.stderr[-800:])
    errs = list(WORK.glob("_ERROR_*"))
    if errs or not aep.exists():
        raise SystemExit(f"AE failed: {[e.name for e in errs]}")
    for s in SHEETS:
        mov = WORK / f"{s['name']}.mov"
        if mov.exists():
            mov.unlink()
        r = subprocess.run([AERENDER, "-project", str(aep), "-comp", s["name"], "-s", "0", "-e", "0",
                            "-RStemplate", "Оптимальные настройки", "-OMtemplate", "Высокое качество с альфа-каналом",
                            "-output", str(mov)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if not mov.exists():
            print(r.stdout[-2000:])
            raise SystemExit(f"aerender failed for {s['name']}")
        png = WORK / f"{s['name']}.png"
        subprocess.run([FFMPEG, "-v", "error", "-y", "-i", str(mov), "-frames:v", "1", "-pix_fmt", "rgba", str(png)], check=True)
        print("rendered", png.name)


def unpremultiply(img):
    """AE's alpha output is premultiplied (matted with black): the glow's colour divided back out of its alpha."""
    px = img.load()
    w, h = img.size
    over = 0
    for y in range(0, h, 7):
        for x in range(0, w, 7):
            r, g, b, a = px[x, y]
            if a and max(r, g, b) > a + 2:
                over += 1
    if over:  # colour above alpha somewhere: straight alpha already
        return img
    data = list(img.getdata())
    out = [(min(255, r * 255 // a), min(255, g * 255 // a), min(255, b * 255 // a), a) if a else (0, 0, 0, 0)
           for r, g, b, a in data]
    img2 = Image.new("RGBA", img.size)
    img2.putdata(out)
    return img2


def bounds_x(img, x0, y0, w, h):
    """the inked columns of a cell (alpha > 40): (left, right) relative to the cell, or None"""
    a = img.crop((x0, y0, x0 + w, y0 + h)).split()[3]
    cols = [x for x in range(w) if max(a.crop((x, 0, x + 1, h)).getdata()) > 40]
    return (cols[0], cols[-1] + 1) if cols else None


def atlas_lua(glyphs):
    lines = ["-- generated by tools/drone_fpv_hud.py from the After Effects render: where each glyph, word and sprite is",
             "-- in textures\\portal_mod\\pm_fpv_glyphs.dds (pixels: x, y, w, h). Do not edit.", "",
             f"W, H = {ATLAS_W}, {ATLAS_H}"]

    def key(ch):
        return {"м": "m", "В": "v", "°": "deg"}.get(ch, ch)

    for name, chars, (cw, chh), y0 in (("BIG", BIG, BIG_CELL, 0), ("SMALL", SMALL, SMALL_CELL, SMALL_Y)):
        lines.append(f"{name} = {{")
        for i, ch in enumerate(chars):
            b = bounds_x(glyphs, i * cw, y0, cw, chh) or (cw // 3, cw * 2 // 3)
            pad = 2
            x = i * cw + max(0, b[0] - pad)
            w = min(cw, b[1] + pad) - max(0, b[0] - pad)
            lines.append(f'\t["{key(ch)}"] = {{ {x}, {y0}, {w}, {chh} }},')
        lines.append("}")
    lines.append("WORD = {")
    for i, (wid, _) in enumerate(WORDS):
        col, row = i % 2, i // 2
        x0, y0 = col * WORD_W, WORD_Y + row * WORD_H
        b = bounds_x(glyphs, x0, y0, WORD_W, WORD_H) or (0, WORD_W)
        lines.append(f"\t{wid} = {{ {x0 + max(0, b[0] - 3)}, {y0}, {min(WORD_W, b[1] + 3) - max(0, b[0] - 3)}, {WORD_H} }},")
    lines.append("}")
    lines.append("SPRITE = {")
    for k, sid in enumerate(SPRITES):
        lines.append(f"\t{sid} = {{ {k * SPRITE}, {SPRITE_Y}, {SPRITE}, {SPRITE} }},")
    lines.append("}")
    ATLAS_LUA.parent.mkdir(parents=True, exist_ok=True)
    ATLAS_LUA.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", ATLAS_LUA)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-ae", action="store_true")
    a = ap.parse_args()
    if not a.no_ae:
        build_ae()
    imgs = {}
    for s in SHEETS:
        img = unpremultiply(Image.open(WORK / f"{s['name']}.png").convert("RGBA"))
        if img.size != (s["w"], s["h"]):
            img = img.resize((s["w"], s["h"]), Image.LANCZOS)
        imgs[s["name"]] = img
        write_dds_bgra(img, TEX / f"pm_fpv_{s['name']}.dds")
        bg = Image.new("RGBA", img.size, (60, 66, 58, 255))
        bg.alpha_composite(img)
        bg.save(WORK / f"preview_{s['name']}.png")
    atlas_lua(imgs["glyphs"])
    print("wrote", TEX / "pm_fpv_*.dds")


if __name__ == "__main__":
    main()

"""The Mi-24 pilot's display (scripts/pm_heli_hud.script), designed and rendered in After Effects.

User, 2026-11-24 (the helicopter, round 2: «Да, весь список» - item 2: the pilot's display drawn in After Effects in the
drone's way and fed with the helicopter's real data). Built like tools/drone_fpv_hud.py: the layout is data here, a
generated ExtendScript draws it in AE (shape and text layers, a dark halo and a glow on each sheet), aerender renders one
frame of each sheet with alpha, ffmpeg pulls it out, and it becomes DDS textures. A Soviet-style phosphor green with
amber and red warnings: the frame (corners, the tape panels, the weapons / hull / collective panels and their labels),
glyphs (digits, words, the ASP-style pipper, the flight path marker, the waterline), the tapes, the key hints.

  python tools/heli_hud.py [--no-ae]      (Pillow; --no-ae reuses the last renders in _gen/heli_hud)
  out: _gen/gamedata/textures/portal_mod/pm_heli_frame.dds    1920x1080 the frame
       _gen/gamedata/textures/portal_mod/pm_heli_glyphs.dds   1024x768  digits (two sizes), words, sprites (white)
       _gen/gamedata/textures/portal_mod/pm_heli_compass.dds  2880x58   heading tape, 6 px a degree, -60..420 deg
       _gen/gamedata/textures/portal_mod/pm_heli_speed.dds    100x960   speed tape, 2 px a km/h, -20..360
       _gen/gamedata/textures/portal_mod/pm_heli_alt.dds      100x2030  height (over the ground) tape, 3 px a metre, -10..600
       _gen/gamedata/textures/portal_mod/pm_heli_hints.dds    1800x96   the key hints: the realistic flight, the simple one
       _gen/gamedata/scripts/pm_heli_atlas.script             where each glyph / word / sprite is (measured)
       _gen/heli_hud/                                         the AE project, its JSX, the renders, previews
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

WORK = ROOT / "_gen" / "heli_hud"
TEX = ROOT / "_gen" / "gamedata" / "textures" / "portal_mod"
ATLAS_LUA = ROOT / "_gen" / "gamedata" / "scripts" / "pm_heli_atlas.script"
AE_EXEC = r"E:\видео\_библиотека эффектов\common\ae_exec.ps1"
AERENDER = r"C:\Program Files\Adobe\Adobe After Effects 2027\Support Files\aerender.exe"
FFMPEG = r"E:\tools\um-local\universal-modder\ffmpeg\bin\ffmpeg.exe"

C1 = [0.55, 1.0, 0.62]       # the HUD's lines: phosphor green
C2 = [0.35, 0.85, 0.45]      # dimmer green (panel strokes)
AMBER = [1.0, 0.72, 0.22]
RED = [1.0, 0.32, 0.25]
WHITE = [1.0, 1.0, 1.0]
BLACK = [0.0, 0.0, 0.0]

# glyph atlas (white; tinted in the game)
BIG = "0123456789.-:%+°"
BIG_CELL = (48, 80)
SMALL = "0123456789.-:%+°"
SMALL_CELL = (30, 48)
SMALL_Y = 80
WORDS = [("real", "РЕАЛИСТИЧНЫЙ"), ("simple", "ПРОСТОЙ"), ("hover", "ЗАВИСАНИЕ"), ("cockpit", "КАБИНА"),
         ("behind", "ВИД СЗАДИ"), ("ground", "НА ЗЕМЛЕ"), ("pullup", "ЗЕМЛЯ"), ("impact", "УДАР"),
         ("fire", "ПОЖАР"), ("bank", "КРЕН"), ("gun_empty", "ПУЛЕМЁТ ПУСТ"), ("rkt_empty", "НАР ПУСТО"),
         ("rearm", "ПЕРЕЗАРЯДКА"), ("rearmed", "БК ПОПОЛНЕН"), ("dead", "ВЕРТОЛЁТ ПОДБИТ"), ("noagl", "---")]
WORD_Y, WORD_H, WORD_W = 128, 48, 512
SPRITE_Y, SPRITE = 528, 128
SPRITES = ["dot", "dot_big", "pipper", "fpm", "waterline", "tick"]
ATLAS_W, ATLAS_H = 1024, 768

HINTS = [
    "МЫШЬ — ЦИКЛИЧЕСКИЙ ШАГ    W/S — НОС ВНИЗ/ВВЕРХ    A/D — ПЕДАЛИ    ПРОБЕЛ/CTRL — ОБЩИЙ ШАГ (SHIFT — БЫСТРЕЕ)    "
    "R — ЗАВИСАНИЕ    V — ПРОСТОЙ РЕЖИМ    F1 — ВИД    ЛКМ — ПУЛЕМЁТ    ПКМ — С-5    F — ВЫЙТИ",
    "МЫШЬ — ОБЗОР    W/S/A/D — ЛЕТЕТЬ    ПРОБЕЛ/CTRL — ВВЕРХ/ВНИЗ    SHIFT — БЫСТРЕЕ    "
    "V — РЕАЛИСТИЧНЫЙ РЕЖИМ    F1 — ВИД    ЛКМ — ПУЛЕМЁТ    ПКМ — С-5    F — ВЫЙТИ",
]
HINT_W, HINT_H = 1800, 48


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
    panel = dict(fill=BLACK, fill_op=30, stroke=1.5, color=C2, stroke_op=70, closed=True)
    # corner brackets, with a notch
    m, L = 44, 86
    for x0, y0, sx, sy in ((m, m, 1, 1), (1920 - m, m, -1, 1), (m, 1080 - m, 1, -1), (1920 - m, 1080 - m, -1, -1)):
        paths.append(P([[x0 + sx * L, y0], [x0, y0], [x0, y0 + sy * L]], 3.0))
        paths.append(P([[x0 + sx * 12, y0 + sy * 18], [x0 + sx * 12, y0 + sy * 40]], 2.0, stroke_op=70))
    # the compass: a panel, a caret, the heading box
    paths.append(P(rect(700, 34, 1220, 92), **panel))
    paths.append(P([[950, 108], [960, 95], [970, 108]], 0, closed=True, fill=C1))
    paths.append(P(rect(905, 112, 1015, 154), 2.0, closed=True, fill=BLACK, fill_op=55))
    texts.append(T("КУРС", 1030, 142, 17, op=70, tr=100))
    # the speed tape (left) and the height tape (right), their pointers at the panels' middle (y 580)
    for cx, side in ((300, 1), (1620, -1)):
        paths.append(P(rect(cx - 50, 400, cx + 50, 760), **panel))
        x_in, x_tip = cx - side * 68, cx + side * 62
        paths.append(P([[x_in, 556], [cx + side * 38, 556], [x_tip, 580], [cx + side * 38, 604], [x_in, 604]], 2.0,
                       closed=True, fill=BLACK, fill_op=75))
    texts += [T("СКОР", 300, 388, 24, "c", tr=120), T("КМ/Ч", 300, 790, 19, "c", op=75, tr=80),
              T("ВЫС", 1620, 388, 24, "c", tr=120), T("М  НАД ЗЕМЛЁЙ", 1620, 790, 17, "c", op=75, tr=40),
              T("ВАР  М/С", 1620, 836, 17, "c", op=75, tr=60)]
    # top left: the type, the mode (word), the view (word)
    texts += [T("МИ-24В", 90, 86, 34, tr=140, bold=True), T("РЕЖИМ ПОЛЁТА", 92, 112, 15, op=65, tr=90)]
    paths.append(P([[90, 122], [360, 122]], 1.2, stroke_op=45))
    # top right: the attitude readouts
    paths.append(P(rect(1470, 60, 1830, 180), **panel))
    texts += [T("КРЕН", 1490, 108, 20, tr=110, op=85), T("ТАНГАЖ", 1490, 160, 20, tr=110, op=85)]
    # bottom left: the weapons
    paths.append(P(rect(70, 880, 600, 1015), **panel))
    texts += [T("ВООРУЖЕНИЕ", 92, 908, 17, tr=120, op=80),
              T("ЯКБ-12,7", 92, 950, 22, tr=60), T("С-5  НАР", 92, 996, 22, tr=60)]
    paths.append(P(rect(380, 930, 580, 944), 1.5, closed=True, stroke_op=70))
    paths.append(P(rect(380, 976, 580, 990), 1.5, closed=True, stroke_op=70))
    # bottom right: the hull
    paths.append(P(rect(1360, 880, 1850, 1015), **panel))
    texts += [T("КОРПУС", 1382, 908, 17, tr=120, op=80)]
    paths.append(P(rect(1382, 960, 1640, 990), 2.0, closed=True))
    for k in range(1, 4):
        x = 1382 + k * 258 / 4
        paths.append(P([[x, 954], [x, 960]], 1.5, stroke_op=60))
    # bottom centre: the collective (общий шаг)
    texts.append(T("ШАГ", 786, 1004, 20, "r", tr=100, op=85))
    paths.append(P(rect(800, 990, 1120, 1004), 1.5, closed=True, stroke_op=70))
    for k in range(1, 4):
        x = 800 + k * 80
        paths.append(P([[x, 984], [x, 990]], 1.5, stroke_op=60))
    paths.append(P([[800 + 320 * 0.588, 980], [800 + 320 * 0.588, 1010]], 2.0, AMBER, stroke_op=90))  # the hover's
    return {"name": "frame", "w": 1920, "h": 1080, "paths": paths, "texts": texts, "glow": [40, 12, 1.0],
            "halo": [0, 8], "vignette": True}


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
    paths.append(P(arc(cx(0), cy, 3.2, 0, 360, 12), 0, closed=True, fill=WHITE))                      # dot
    paths.append(P(arc(cx(1), cy, 5.5, 0, 360, 16), 0, closed=True, fill=WHITE))                      # big dot
    # the pipper (ASP style): a broken ring, 4 ticks outside, a centre dot
    for a in (10, 100, 190, 280):
        paths.append(P(arc(cx(2), cy, 40, a, a + 70), 3.2, WHITE))
    for a in (0, 90, 180, 270):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        paths.append(P([[cx(2) + ca * 44, cy + sa * 44], [cx(2) + ca * 58, cy + sa * 58]], 3.2, WHITE))
    paths.append(P(arc(cx(2), cy, 3.5, 0, 360, 12), 0, closed=True, fill=WHITE))
    # the flight path marker: a circle with wings and a fin
    paths.append(P(arc(cx(3), cy, 13, 0, 360, 24), 3.0, WHITE, closed=True))
    paths += [P([[cx(3) - 13, cy], [cx(3) - 40, cy]], 3.0, WHITE), P([[cx(3) + 13, cy], [cx(3) + 40, cy]], 3.0, WHITE),
              P([[cx(3), cy - 13], [cx(3), cy - 28]], 3.0, WHITE)]
    # the waterline (where the nose points): a W
    w = 22
    paths.append(P([[cx(4) - 52, cy], [cx(4) - w, cy], [cx(4) - w / 2, cy + 14], [cx(4), cy], [cx(4) + w / 2, cy + 14],
                    [cx(4) + w, cy], [cx(4) + 52, cy]], 3.0, WHITE))
    # a tick (the bank scale's pointer)
    paths.append(P([[cx(5) - 12, cy + 16], [cx(5), cy - 6], [cx(5) + 12, cy + 16]], 0, closed=True, fill=WHITE))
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


def tape_sheet(name, lo, hi, ppu, minor, major, label, ticks_right):
    paths, texts = [], []
    height = (hi - lo) * ppu + 200
    for v in range(lo, hi + 1, minor):
        y = (hi - v) * ppu + 100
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


def hints_sheet():
    texts = [T(h, HINT_W / 2, HINT_H * i + 34, 22, "c", WHITE, tr=40) for i, h in enumerate(HINTS)]
    return {"name": "hints", "w": HINT_W, "h": HINT_H * len(HINTS), "paths": [], "texts": texts, "glow": [50, 4, 0.7],
            "halo": [0, 5], "vignette": False}


SPEED = (-20, 360, 2)   # lo, hi, px a unit
ALT = (-10, 600, 3)
SHEETS = [frame_sheet(), glyph_sheet(), compass_sheet(),
          tape_sheet("speed", SPEED[0], SPEED[1], SPEED[2], 10, 50, 50, True),
          tape_sheet("alt", ALT[0], ALT[1], ALT[2], 5, 25, 25, False),
          hints_sheet()]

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
      v.property("ADBE Transform Group").property("ADBE Opacity").setValue(34);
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
    for e in WORK.glob("_ERROR_*"):
        e.unlink()
    aep = WORK / "heli_hud.aep"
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


def atlas_lua(glyphs, hints):
    lines = ["-- generated by tools/heli_hud.py from the After Effects render: where each glyph, word and sprite is",
             "-- in textures\\portal_mod\\pm_heli_glyphs.dds (pixels: x, y, w, h). Do not edit.", "",
             f"W, H = {ATLAS_W}, {ATLAS_H}",
             f"SPEED = {{ lo = {SPEED[0]}, hi = {SPEED[1]}, ppu = {SPEED[2]} }}",
             f"ALT = {{ lo = {ALT[0]}, hi = {ALT[1]}, ppu = {ALT[2]} }}"]

    def key(ch):
        return {"°": "deg"}.get(ch, ch)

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
    lines.append("HINT = {")
    for i, wid in enumerate(("real", "simple")):
        b = bounds_x(hints, 0, i * HINT_H, HINT_W, HINT_H) or (0, HINT_W)
        lines.append(f"\t{wid} = {{ {max(0, b[0] - 4)}, {i * HINT_H}, {min(HINT_W, b[1] + 4) - max(0, b[0] - 4)}, {HINT_H} }},")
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
        write_dds_bgra(img, TEX / f"pm_heli_{s['name']}.dds")
        bg = Image.new("RGBA", img.size, (60, 66, 58, 255))
        bg.alpha_composite(img)
        bg.save(WORK / f"preview_{s['name']}.png")
    atlas_lua(imgs["glyphs"], imgs["hints"])
    print("wrote", TEX / "pm_heli_*.dds")


if __name__ == "__main__":
    main()

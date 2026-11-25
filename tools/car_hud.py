"""Textures for the vehicles' dashboard (scripts/pm_car_hud.script; user, 2026-11-24: «интерфейсов всяких все-таки не
хватает, а то ты просто едешь, у тебя экран пустой и все»). Drawn here - no outside assets: a worn Soviet instrument
cluster, a speedometer and a tachometer in chrome rings, the fuel gauge, the gear window and four warning lamps.
  python tools/car_hud.py [--preview out.png]   (Pillow + numpy; the universal-modder venv's python has them)
  out: _gen/gamedata/textures/portal_mod/
       pm_dash_car.dds    the Niva's plate: speedometer 0-160 km/h, tachometer 0-6 x1000 (red from 5000)
       pm_dash_bike.dds   the junk bike's (rusty, cracked glass): 0-120 km/h, 0-8 x1000 (red from 6500)
       pm_dash_needle.dds a needle pointing up from the middle of a square (rotated by the HUD round its centre)
       pm_dash_lamps.dds  4 lamps x 2 states (48 px cells; row 0 off, row 1 lit): hand brake, headlights, ignition off,
                          damage
       pm_dash_digits.dds white glyphs for the readouts (0-9 .) and the gear (N R 1-6), tinted by the HUD
The layout (design units: the HUD's 768-high space, x from the plate's centre) is LAYOUT below; pm_car_hud.script keeps
the same numbers.
"""
import argparse
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from make_icons import write_dds_bgra  # noqa: E402

OUT = ROOT / "_gen" / "gamedata" / "textures" / "portal_mod"
FONT = r"C:\Windows\Fonts\bahnschrift.ttf"

# design units (pm_car_hud.script has the same)
LAYOUT = {
    "W": 450, "H": 160, "corner": 20,
    "speedo": (-140, 2, 70), "tacho": (140, 2, 70),  # centre x, y, face radius
    "lamps": [(-45, -52), (-15, -52), (15, -52), (45, -52)], "lamp_r": 12,
    "fuel": (0, 16, 34), "fuel_sweep": 55,  # pivot x, y, radius; +-deg from straight up
    "gear": (0, 48, 40, 30),  # centre x, y, w, h
    "sweep": 120,  # dials: +-deg from straight up (0 at -120, the top of the scale at +120)
}
K = 1.4  # texture px per design unit (the HUD draws the plate at HUD_SCALE 0.72: 1 unit ~ 1 px at 1080p; no mips in
# these DDS, so a texture much finer than the screen shimmers)
SS = 4  # supersampling

VEHICLES = {
    "car": {"speed_max": 160, "speed_major": 20, "speed_minor": 10, "rpm_max": 6, "rpm_red": 5.0,
            "plate": (50, 53, 47), "rust": 0.10, "crack": False, "seed": 3},
    "bike": {"speed_max": 120, "speed_major": 20, "speed_minor": 5, "rpm_max": 8, "rpm_red": 6.5,
             "plate": (58, 47, 38), "rust": 0.32, "crack": True, "seed": 11},
}

CREAM = (232, 226, 204)
NEEDLE_PX = 192  # a 2 x 70 unit square at K
LAMP_PX = 48  # lamp cells in pm_dash_lamps
# pm_dash_digits: white glyphs, tinted by the HUD. Row 0 the readouts (cells READ_W x READ_H at y 0), row 1 the gear
# (cells GEAR_W x GEAR_H at y READ_H)
READ_GLYPHS, READ_W, READ_H = "0123456789.", 16, 24
GEAR_GLYPHS, GEAR_W, GEAR_H = "NR123456", 32, 44
RED = (226, 52, 36)


def font(px, style="SemiBold Condensed"):
    f = ImageFont.truetype(FONT, max(6, int(px)))
    try:
        f.set_variation_by_name(style)
    except Exception:
        pass
    return f


def noise(w, h, scale, rng, octaves=4):
    """value noise in 0..1, w x h"""
    acc = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        s = max(2, int(scale / (2 ** o)))
        gw, gh = w // s + 2, h // s + 2
        g = rng.random((gh, gw)).astype(np.float32)
        img = Image.fromarray((g * 255).astype(np.uint8)).resize((gw * s, gh * s), Image.BICUBIC)
        acc += amp * (np.asarray(img, np.float32)[:h, :w] / 255.0)
        tot += amp
        amp *= 0.5
    return acc / tot


class Canvas:
    """draws in design units (origin = the plate's centre) on a supersampled RGBA image"""

    def __init__(self, w_units, h_units, k):
        self.k = k
        self.W, self.H = int(round(w_units * k)), int(round(h_units * k))
        self.img = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def p(self, x, y):
        return (self.W / 2 + x * self.k, self.H / 2 + y * self.k)

    def circle(self, x, y, r, **kw):
        cx, cy = self.p(x, y)
        rr = r * self.k
        self.d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], **kw)

    def mask_circle(self, x, y, r):
        m = Image.new("L", self.img.size, 0)
        cx, cy = self.p(x, y)
        rr = r * self.k
        ImageDraw.Draw(m).ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=255)
        return m

    def text(self, x, y, s, px, fill, style="SemiBold Condensed", anchor="mm"):
        self.d.text(self.p(x, y), s, font=font(px * self.k, style), fill=fill, anchor=anchor)


def polar(cx, cy, r, deg):
    a = math.radians(deg)
    return cx + r * math.sin(a), cy - r * math.cos(a)


def paste_layer(base, layer, mask=None):
    if mask is not None:
        a = ImageChops.multiply(layer.getchannel("A"), mask)
        layer = layer.copy()
        layer.putalpha(a)
    base.alpha_composite(layer)


def chrome_ring(cv, x, y, r0, r1):
    """a dull chrome bezel between radii r0 < r1: light top-left, dark bottom-right"""
    cx, cy = cv.p(x, y)
    W, H = cv.img.size
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx, dy = (xx - cx) / cv.k, (yy - cy) / cv.k
    rad = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    t = 0.5 + 0.5 * np.cos(ang + math.radians(135))  # 1 at the top-left
    across = np.clip((rad - r0) / max(1e-3, (r1 - r0)), 0, 1)
    v = 52 + 92 * t + 34 * np.sin(across * math.pi) - 26 * across
    v = np.clip(v, 0, 255)
    ring = (rad >= r0) & (rad <= r1)
    a = np.where(ring, 255, 0).astype(np.uint8)
    rgb = np.stack([v * 0.98, v, v * 1.02], -1).astype(np.uint8)
    layer = Image.fromarray(np.dstack([rgb, a]), "RGBA")
    cv.img.alpha_composite(layer)


def dial(cv, x, y, r, vmax, major, minor, label, sub, red_from=None, numbers_div=1, crack=False, rng=None):
    sw = LAYOUT["sweep"]
    k = cv.k
    # recess shadow, bezel, face
    sh = Image.new("RGBA", cv.img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    cx, cy = cv.p(x + 1.5, y + 2.5)
    rr = (r + 6) * k
    sd.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(0, 0, 0, 170))
    cv.img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(3 * k)))
    chrome_ring(cv, x, y, r, r + 4.5)
    cv.circle(x, y, r, fill=(16, 16, 15, 255))
    # face vignette
    W, H = cv.img.size
    pcx, pcy = cv.p(x, y)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    rad = np.hypot(xx - pcx, yy - pcy) / (r * k)
    vig = np.clip((rad - 0.55) / 0.45, 0, 1) * (rad <= 1)
    v = Image.fromarray((vig * 120).astype(np.uint8))
    blk = Image.new("RGBA", cv.img.size, (0, 0, 0, 0))
    blk.putalpha(v)
    cv.img.alpha_composite(blk)
    d = cv.d
    # red zone
    if red_from is not None:
        a0 = -sw + 2 * sw * red_from / vmax
        a1 = sw
        box = [pcx - (r - 3) * k, pcy - (r - 3) * k, pcx + (r - 3) * k, pcy + (r - 3) * k]
        d.arc(box, start=a0 - 90, end=a1 - 90, fill=RED + (255,), width=int(5 * k))
    # ticks
    n_minor = int(round(vmax / minor))
    for i in range(n_minor + 1):
        val = i * minor
        a = -sw + 2 * sw * val / vmax
        is_major = abs(val / major - round(val / major)) < 1e-6
        half = (not is_major) and abs((val * 2) / major - round((val * 2) / major)) < 1e-6
        l = 11 if is_major else (7.5 if half else 5)
        wdt = 2.6 if is_major else 1.3
        col = RED if (red_from is not None and val >= red_from - 1e-6) else CREAM
        p0 = polar(pcx, pcy, (r - 2) * k, a)
        p1 = polar(pcx, pcy, (r - 2 - l) * k, a)
        d.line([p0, p1], fill=col + (255,), width=max(1, int(wdt * k)))
        if is_major:
            pn = polar(pcx, pcy, (r - 23) * k, a)
            num = val / numbers_div
            s = str(int(round(num)))
            d.text(pn, s, font=font(12.5 * k), fill=col + (255,), anchor="mm")
    # labels
    cv.text(x, y - r * 0.38, label, 8.5, CREAM + (220,))
    if sub:
        cv.text(x, y - r * 0.38 + 9, sub, 6, CREAM + (170,), style="Condensed")
    # a window for the digital readout under the hub
    bx, by = x, y + r * 0.44
    p0, p1 = cv.p(bx - 21, by - 8.5), cv.p(bx + 21, by + 8.5)
    d.rounded_rectangle([p0, p1], radius=2.5 * k, fill=(6, 6, 6, 255), outline=(70, 70, 66, 255), width=max(1, int(0.8 * k)))
    # glass: a soft highlight on the upper left, a crack on junk
    gl = Image.new("RGBA", cv.img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(gl)
    gcx, gcy = cv.p(x - r * 0.25, y - r * 0.35)
    gd.ellipse([gcx - r * 0.75 * k, gcy - r * 0.45 * k, gcx + r * 0.75 * k, gcy + r * 0.45 * k], fill=(255, 255, 255, 20))
    if crack and rng is not None:
        sx, sy = cv.p(x + r * 0.45, y - r * 0.55)
        for _ in range(5):
            px_, py_ = sx, sy
            ang = rng.uniform(0, 2 * math.pi)
            for _s in range(rng.integers(4, 9)):
                ang += rng.uniform(-0.6, 0.6)
                ln = rng.uniform(4, 12) * k
                qx, qy = px_ + ln * math.cos(ang), py_ + ln * math.sin(ang)
                gd.line([(px_, py_), (qx, qy)], fill=(235, 240, 240, 150), width=max(1, int(0.7 * k)))
                px_, py_ = qx, qy
    cv.img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(0.4 * k)), )
    # the glass stays inside the face
    return


def fuel_gauge(cv):
    x, y, r = LAYOUT["fuel"]
    sw = LAYOUT["fuel_sweep"]
    d, k = cv.d, cv.k
    pcx, pcy = cv.p(x, y)
    # a black sector face
    box = [pcx - (r + 6) * k, pcy - (r + 6) * k, pcx + (r + 6) * k, pcy + (r + 6) * k]
    d.pieslice(box, start=-90 - sw - 12, end=-90 + sw + 12, fill=(14, 14, 13, 255), outline=(88, 88, 82, 255),
               width=max(1, int(1.2 * k)))
    for i in range(5):
        a = -sw + 2 * sw * i / 4
        l = 8 if i % 2 == 0 else 5
        col = RED if i == 0 else CREAM
        d.line([polar(pcx, pcy, (r + 2) * k, a), polar(pcx, pcy, (r + 2 - l) * k, a)], fill=col + (255,),
               width=max(1, int((2.2 if i % 2 == 0 else 1.2) * k)))
    for s, a in (("0", -sw), ("½", 0), ("1", sw)):
        d.text(polar(pcx, pcy, (r - 13) * k, a), s, font=font(8 * k), fill=CREAM + (255,), anchor="mm")
    # the pump icon
    ix, iy = cv.p(x, y - 8)
    s = k
    d.rectangle([ix - 4 * s, iy - 5 * s, ix + 2 * s, iy + 4 * s], fill=CREAM + (200,))
    d.rectangle([ix - 3 * s, iy - 4 * s, ix + 1 * s, iy - 1.5 * s], fill=(14, 14, 13, 255))
    d.line([(ix + 2 * s, iy - 2 * s), (ix + 4.5 * s, iy), (ix + 4.5 * s, iy + 3 * s)], fill=CREAM + (200,),
           width=max(1, int(1.1 * s)))


def gear_window(cv):
    x, y, w, h = LAYOUT["gear"]
    k = cv.k
    p0, p1 = cv.p(x - w / 2 - 3, y - h / 2 - 3), cv.p(x + w / 2 + 3, y + h / 2 + 3)
    sh = Image.new("RGBA", cv.img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([p0, p1], radius=5 * k, fill=(0, 0, 0, 160))
    cv.img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(2 * k)))
    q0, q1 = cv.p(x - w / 2, y - h / 2), cv.p(x + w / 2, y + h / 2)
    cv.d.rounded_rectangle([q0, q1], radius=4 * k, fill=(8, 8, 7, 255), outline=(96, 96, 90, 255), width=max(1, int(1.2 * k)))


def lamp_recesses(cv):
    for (x, y) in LAYOUT["lamps"]:
        cv.circle(x + 0.8, y + 1.2, LAYOUT["lamp_r"] + 1.5, fill=(0, 0, 0, 150))
        chrome_ring(cv, x, y, LAYOUT["lamp_r"], LAYOUT["lamp_r"] + 2)
        cv.circle(x, y, LAYOUT["lamp_r"], fill=(10, 10, 9, 255))


def plate(spec):
    rng = np.random.default_rng(spec["seed"])
    k = K * SS
    margin = 10  # shadow room, units
    W_u, H_u = LAYOUT["W"] + 2 * margin, LAYOUT["H"] + 2 * margin
    cv = Canvas(W_u, H_u, k)
    W, H = cv.img.size
    # drop shadow
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    p0, p1 = cv.p(-LAYOUT["W"] / 2 + 2, -LAYOUT["H"] / 2 + 4), cv.p(LAYOUT["W"] / 2 + 2, LAYOUT["H"] / 2 + 4)
    ImageDraw.Draw(sh).rounded_rectangle([p0, p1], radius=LAYOUT["corner"] * k, fill=(0, 0, 0, 150))
    cv.img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(4 * k)))
    # the plate: painted steel, worn
    m = Image.new("L", (W, H), 0)
    p0, p1 = cv.p(-LAYOUT["W"] / 2, -LAYOUT["H"] / 2), cv.p(LAYOUT["W"] / 2, LAYOUT["H"] / 2)
    ImageDraw.Draw(m).rounded_rectangle([p0, p1], radius=LAYOUT["corner"] * k, fill=255)
    mask = np.asarray(m, np.float32) / 255
    n1 = noise(W, H, 60 * SS, rng)
    n2 = noise(W, H, 8 * SS, rng, 3)
    base = np.array(spec["plate"], np.float32)
    col = base[None, None, :] * (0.82 + 0.36 * n1[..., None]) + (n2[..., None] - 0.5) * 16
    # edge wear: bare metal where the noise is high near the outline
    dist = np.asarray(m.filter(ImageFilter.GaussianBlur(6 * k)), np.float32) / 255
    edge = np.clip((1 - dist) * 2.2, 0, 1) * mask
    chips = noise(W, H, 5 * SS, rng, 3)
    wear = (chips > 0.70 - 0.10 * edge) & (edge > 0.45)
    metal = np.array([112, 108, 100], np.float32) * (0.75 + 0.3 * n2[..., None])
    col = np.where(wear[..., None], metal, col)
    # rust: blobs and runs
    nr = noise(W, H, 30 * SS, rng, 4)
    runs = noise(W, H, 4 * SS, rng, 2)
    yv = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    rust_amt = np.clip((nr + 0.25 * yv * runs - (1 - spec["rust"])) / 0.25, 0, 1) * (0.55 + 0.45 * n2)
    rust = np.array([92, 50, 28], np.float32) * (0.6 + 0.6 * n2[..., None])
    col = col * (1 - rust_amt[..., None]) + rust * rust_amt[..., None]
    # bevel
    sx = np.asarray(m.filter(ImageFilter.GaussianBlur(2.5 * k)), np.float32) / 255
    gy, gx = np.gradient(sx)
    light = (gx + gy) * 255 * 3 * k  # lit from the top left
    col = col + light[..., None]
    col = np.clip(col, 0, 255)
    a = (mask * 240).astype(np.uint8)
    layer = Image.fromarray(np.dstack([col.astype(np.uint8), a]), "RGBA")
    cv.img.alpha_composite(layer)
    # screws
    for sxu, syu in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        x, y = sxu * (LAYOUT["W"] / 2 - 11), syu * (LAYOUT["H"] / 2 - 11)
        if abs(x) > 200 and abs(y) > 60:
            cv.circle(x + 0.5, y + 0.8, 4.6, fill=(0, 0, 0, 140))
            chrome_ring(cv, x, y, 0, 4)
            p0, p1 = cv.p(x - 3, y + 1.2), cv.p(x + 3, y - 1.2)
            cv.d.line([p0, p1], fill=(40, 40, 38, 255), width=max(1, int(1.1 * k)))
    # instruments
    sx_, sy_, sr = LAYOUT["speedo"]
    dial(cv, sx_, sy_, sr, spec["speed_max"], spec["speed_major"], spec["speed_minor"], "км/ч", None,
         crack=spec["crack"], rng=rng)
    tx, ty, tr = LAYOUT["tacho"]
    dial(cv, tx, ty, tr, spec["rpm_max"] * 1000, 1000, 500, "×1000", "об/мин", red_from=spec["rpm_red"] * 1000,
         numbers_div=1000)
    fuel_gauge(cv)
    gear_window(cv)
    lamp_recesses(cv)
    # grime over everything on the plate
    g = noise(W, H, 40 * SS, rng, 4)
    grime = (np.clip((g - 0.55) / 0.45, 0, 1) * 70 * mask).astype(np.uint8)
    gl = Image.new("RGBA", (W, H), (40, 32, 20, 0))
    gl.putalpha(Image.fromarray(grime))
    cv.img.alpha_composite(gl)
    out = cv.img.resize((int(W_u * K), int(H_u * K)), Image.LANCZOS)
    return out, margin


def needle():
    S = 1024
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    c = S / 2
    r = S / 2  # = the dial's face radius
    shadow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)

    def shape(dx, dy):
        tip = 0.86 * r
        tail = 0.22 * r
        wb, wt = 0.045 * r, 0.012 * r
        return [(c + dx - wt, c + dy - tip), (c + dx + wt, c + dy - tip), (c + dx + wb, c + dy + 0.02 * r),
                (c + dx + wb * 1.3, c + dy + tail), (c + dx - wb * 1.3, c + dy + tail), (c + dx - wb, c + dy + 0.02 * r)]

    sd.polygon(shape(0.012 * r, 0.02 * r), fill=(0, 0, 0, 150))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(0.012 * r)))
    d = ImageDraw.Draw(img)
    d.polygon(shape(0, 0), fill=(255, 112, 26, 255))
    # a lighter middle line
    d.line([(c, c - 0.84 * r), (c, c)], fill=(255, 186, 110, 255), width=int(0.012 * r))
    # the hub
    hr = 0.13 * r
    d.ellipse([c - hr * 1.15 + 6, c - hr * 1.15 + 9, c + hr * 1.15 + 6, c + hr * 1.15 + 9], fill=(0, 0, 0, 120))
    for i in range(24, 0, -1):
        t = i / 24
        v = int(40 + 110 * (1 - t))
        rr = hr * t
        d.ellipse([c - rr - (1 - t) * hr * 0.25, c - rr - (1 - t) * hr * 0.25, c + rr - (1 - t) * hr * 0.25,
                   c + rr - (1 - t) * hr * 0.25], fill=(v, v, v - 4, 255))
    return img.resize((NEEDLE_PX, NEEDLE_PX), Image.LANCZOS)


def lamps():
    C = 64 * 4
    img = Image.new("RGBA", (4 * C, 2 * C), (0, 0, 0, 0))
    colors = [(255, 58, 40), (80, 255, 110), (255, 170, 40), (255, 58, 40)]

    def icon(d, i, cx, cy, col, s):
        w = max(2, int(0.07 * s))
        if i == 0:  # hand brake: (P) in a circle with arcs
            r = 0.26 * s
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=w)
            for side in (-1, 1):
                rr = 0.38 * s
                start = 120 if side < 0 else -60
                d.arc([cx - rr, cy - rr, cx + rr, cy + rr], start=start, end=start + 120, fill=col, width=w)
            d.text((cx, cy + 0.01 * s), "P", font=font(0.36 * s, "Bold"), fill=col, anchor="mm")
        elif i == 1:  # headlights: a lamp with beams
            r = 0.2 * s
            d.chord([cx - 0.3 * s - r, cy - r, cx - 0.3 * s + r * 1.6, cy + r], start=90, end=270, fill=col)
            d.rectangle([cx - 0.3 * s, cy - r, cx - 0.06 * s, cy + r], fill=col)
            for k in range(-2, 3):
                y = cy + k * 0.1 * s
                d.line([(cx + 0.04 * s, y), (cx + 0.36 * s, y + 0.04 * s)], fill=col, width=w)
        elif i == 2:  # ignition off: a battery
            d.rectangle([cx - 0.32 * s, cy - 0.18 * s, cx + 0.32 * s, cy + 0.24 * s], outline=col, width=w)
            d.rectangle([cx - 0.24 * s, cy - 0.27 * s, cx - 0.12 * s, cy - 0.18 * s], fill=col)
            d.rectangle([cx + 0.12 * s, cy - 0.27 * s, cx + 0.24 * s, cy - 0.18 * s], fill=col)
            d.text((cx - 0.17 * s, cy + 0.03 * s), "−", font=font(0.3 * s, "Bold"), fill=col, anchor="mm")
            d.text((cx + 0.17 * s, cy + 0.03 * s), "+", font=font(0.3 * s, "Bold"), fill=col, anchor="mm")
        else:  # damage: ! in a triangle
            d.polygon([(cx, cy - 0.34 * s), (cx + 0.36 * s, cy + 0.28 * s), (cx - 0.36 * s, cy + 0.28 * s)], outline=col,
                      width=w)
            d.text((cx, cy + 0.06 * s), "!", font=font(0.38 * s, "Bold"), fill=col, anchor="mm")

    for i, col in enumerate(colors):
        for row in range(2):
            cell = Image.new("RGBA", (C, C), (0, 0, 0, 0))
            d = ImageDraw.Draw(cell)
            cx = cy = C / 2
            if row == 0:
                d.ellipse([C * 0.04, C * 0.04, C * 0.96, C * 0.96], fill=(14, 14, 13, 255))
                icon(d, i, cx, cy, (62, 62, 58, 255), C)
            else:
                glow = Image.new("RGBA", (C, C), (0, 0, 0, 0))
                gd = ImageDraw.Draw(glow)
                gd.ellipse([C * 0.04, C * 0.04, C * 0.96, C * 0.96], fill=tuple(int(v * 0.35) for v in col) + (255,))
                cell.alpha_composite(glow)
                ic = Image.new("RGBA", (C, C), (0, 0, 0, 0))
                icon(ImageDraw.Draw(ic), i, cx, cy, col + (255,), C)
                bl = ic.filter(ImageFilter.GaussianBlur(C * 0.05))
                cell.alpha_composite(bl)
                cell.alpha_composite(ic)
                hot = Image.new("RGBA", (C, C), (0, 0, 0, 0))
                icon(ImageDraw.Draw(hot), i, cx, cy, (255, 250, 230, 140), C)
                cell.alpha_composite(hot.filter(ImageFilter.GaussianBlur(C * 0.008)))
            img.alpha_composite(cell, (i * C, row * C))
    return img.resize((4 * LAMP_PX, 2 * LAMP_PX), Image.LANCZOS)


def digits():
    S = 4
    W, H = 256, READ_H + GEAR_H
    img = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    fr = font(READ_H * 0.86 * S, "SemiBold Condensed")
    for i, ch in enumerate(READ_GLYPHS):
        d.text(((i + 0.5) * READ_W * S, READ_H * 0.53 * S), ch, font=fr, fill=(255, 255, 255, 255), anchor="mm")
    fg = font(GEAR_H * 0.9 * S, "Bold Condensed")
    for i, ch in enumerate(GEAR_GLYPHS):
        d.text(((i + 0.5) * GEAR_W * S, (READ_H + GEAR_H * 0.53) * S), ch, font=fg, fill=(255, 255, 255, 255), anchor="mm")
    img = img.resize((W, H), Image.LANCZOS)
    # a faint glow, as on a lit dial
    glow = img.filter(ImageFilter.GaussianBlur(1.6))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(Image.merge("RGBA", (*glow.split()[:3], glow.getchannel("A").point(lambda v: v * 0.6))))
    out.alpha_composite(img)
    return out


def preview(path, plates, ndl, lmp):
    """the plates with needles at a few readings and the lamps lit, over a game-ish background"""
    rows = []
    for name, (pl, margin) in plates.items():
        bg = Image.new("RGBA", pl.size, (92, 88, 70, 255))
        g = Image.fromarray((noise(pl.size[0], pl.size[1], 80, np.random.default_rng(1)) * 90).astype(np.uint8))
        bg = Image.merge("RGBA", (g.point(lambda v: v + 50), g.point(lambda v: v + 50), g.point(lambda v: v + 35),
                                   Image.new("L", pl.size, 255)))
        bg.alpha_composite(pl)

        def put_needle(cxu, cyu, ru, deg):
            n = ndl.resize((int(2 * ru * K), int(2 * ru * K)), Image.LANCZOS).rotate(-deg, Image.BICUBIC)
            x = int(pl.size[0] / 2 + cxu * K - n.size[0] / 2)
            y = int(pl.size[1] / 2 + cyu * K - n.size[1] / 2)
            bg.alpha_composite(n, (x, y))

        sx, sy, sr = LAYOUT["speedo"]
        tx, ty, tr = LAYOUT["tacho"]
        fx, fy, fr = LAYOUT["fuel"]
        put_needle(sx, sy, sr, -120 + 240 * 0.38)
        put_needle(tx, ty, tr, -120 + 240 * 0.55)
        put_needle(fx, fy, fr * 1.05, LAYOUT["fuel_sweep"] * 0.5)
        for i, (lx, ly) in enumerate(LAYOUT["lamps"]):
            row = 1 if i in (0, 1) else 0
            cell = lmp.crop((i * LAMP_PX, row * LAMP_PX, (i + 1) * LAMP_PX, (row + 1) * LAMP_PX)).resize((int(24 * K), int(24 * K)), Image.LANCZOS)
            bg.alpha_composite(cell, (int(pl.size[0] / 2 + lx * K - cell.size[0] / 2), int(pl.size[1] / 2 + ly * K - cell.size[1] / 2)))
        d = ImageDraw.Draw(bg)
        gx, gy, _, _ = LAYOUT["gear"]
        d.text((pl.size[0] / 2 + gx * K, pl.size[1] / 2 + gy * K), "3", font=font(26 * K, "Bold"), fill=(255, 170, 60, 255), anchor="mm")
        d.text((pl.size[0] / 2 + sx * K, pl.size[1] / 2 + (sy + sr * 0.44) * K), "61", font=font(11 * K, "Bold"), fill=(235, 230, 210, 255), anchor="mm")
        rows.append(bg)
    W = max(r.size[0] for r in rows)
    out = Image.new("RGBA", (W, sum(r.size[1] for r in rows)), (0, 0, 0, 255))
    y = 0
    for r in rows:
        out.alpha_composite(r, (0, y))
        y += r.size[1]
    out.convert("RGB").save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    plates = {name: plate(spec) for name, spec in VEHICLES.items()}
    ndl = needle()
    lmp = lamps()
    for name, (img, _m) in plates.items():
        write_dds_bgra(img, OUT / f"pm_dash_{name}.dds")
        print("wrote", OUT / f"pm_dash_{name}.dds", img.size)
    write_dds_bgra(ndl, OUT / "pm_dash_needle.dds")
    write_dds_bgra(lmp, OUT / "pm_dash_lamps.dds")
    write_dds_bgra(digits(), OUT / "pm_dash_digits.dds")
    print("wrote needle, lamps; plate texture covers", LAYOUT["W"] + 20, "x", LAYOUT["H"] + 20, "units (10 of shadow round it)")
    if a.preview:
        preview(a.preview, plates, ndl, lmp)
        print("preview", a.preview)


if __name__ == "__main__":
    main()

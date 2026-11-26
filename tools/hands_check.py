"""Check a `replay:hands` lab take (scripts/pm_replay_hands_test.script, engine E53d): the live first-person frames against
the replay's H1 on the take's own camera at the same take time - the gun in the same place, the muzzle flashes on the same
frames - and contact sheets of every part (H1..H6).
  python tools/hands_check.py _videos/<take>.mp4 _videos/<take>.log _frames/<take>
(the log: the game's xray_*.log of that run; numpy and Pillow, so not with -I)

The lab's video loses the stalls (loading, the take's opening), so a log clock is not a video time. The live part is
anchored on its shots (the AK's rounds going down in the "L" rows, the flashes in the video), the replay on the live
frames themselves: the world part of the picture (above the gun) matched over all of H1."""
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FF = r"E:\tools\um-local\universal-modder\ffmpeg\bin\ffmpeg.exe"
SW, SH = 192, 108  # the analysis frames
video, log, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
L = log.read_text(encoding="cp1251", errors="ignore").splitlines()

ev, marks = {}, {}
rows = {"L": [], "P": [], "F": []}
shot_t = {}
for l in L:
    i = l.find("HANDSTEST ")
    if i < 0:
        continue
    m = l[i + 10:]
    mm = re.match(r"shot (\d+) t=([\d.]+) item=(\S+)", m)
    if mm:
        shot_t[int(mm.group(1))] = (float(mm.group(2)), mm.group(3))
        continue
    if m[:2] in ("L ", "P ", "F "):
        kv = dict(x.split("=", 1) for x in m[2:].split() if "=" in x)
        rows[m[0]].append({k: (float(v) if re.fullmatch(r"-?[\d.]+", v) else v) for k, v in kv.items()})
        continue
    mm = re.match(r"mark (\S+) t=([\d.]+) clock=([\d.]+)", m)
    if mm:
        marks[mm.group(1)] = (float(mm.group(2)), float(mm.group(3)))
        continue
    mm = re.match(r"mark (\S+) clock=([\d.]+)", m)
    if mm:
        marks[mm.group(1)] = (None, float(mm.group(2)))
        continue
    for key, rx in (("armed", r"armed clock=([\d.]+)"), ("rec", r"rec start clock=([\d.]+)"), ("stop", r"rec stop clock=([\d.]+)"),
                    ("H1", r"H1 start clock=([\d.]+)"), ("H2", r"H2 start clock=([\d.]+)"), ("H3", r"H3 start clock=([\d.]+)")):
        mm = re.match(rx, m)
        if mm:
            ev[key] = float(mm.group(1))
    if m.startswith(("H1 end", "H2 end", "H3 end", "H4", "H5", "H6", "open ", "two guns", "take camera")):
        print(m[:300])
print("events", ev)
print("marks", {k: v[0] for k, v in marks.items()})
# two guns in turn: E27 logs the hand each shot goes to, E77 (engine) the side its flame, smoke and shell came from
fired, e77 = None, []
for l in L:
    mm = re.search(r"portal-mod E27: shot \[[^\]]*\] -> (left|right) hand", l)
    if mm:
        fired = mm.group(1)
    mm = re.search(r"portal-mod E77: the shot's flame, smoke and shell from the (left|right) hand \(([-+\d.]+) m\)", l)
    if mm:
        e77.append((fired, mm.group(1), float(mm.group(2))))
        fired = None
if e77:
    ok = sum(1 for f, s, _ in e77 if f == s)
    print(f"E27/E77 shots in turn: {len(e77)}, the flame from the hand that fired in {ok}: "
          + ", ".join(f"{f}->{s} {x:+.2f}" for f, s, x in e77))
A = ev["armed"]

# the video's frames, small and grey, all at once
probe = subprocess.run([FF, "-hide_banner", "-i", str(video)], capture_output=True, text=True, errors="ignore").stderr
FPS = float(re.search(r"([\d.]+) fps", probe).group(1))
raw = subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-threads", "4", "-i", str(video), "-vf", f"scale={SW}:{SH},format=gray",
                      "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
V = np.frombuffer(raw, np.uint8).reshape(-1, SH, SW).astype(np.float32)
N = len(V)
print(f"video {N} frames at {FPS} fps ({N / FPS:.1f} s)")


def fr(vt):  # a video time -> a frame index
    return int(min(max(round(vt * FPS), 0), N - 1))


WORLD = (slice(int(SH * 0.08), int(SH * 0.42)), slice(int(SW * 0.05), int(SW * 0.95)))  # above the gun, below the top edge
GUN_R = (slice(int(SH * 0.45), int(SH * 0.92)), slice(int(SW * 0.45), int(SW * 0.86)))  # the right hand's gun (the ammo box below)
GUN_L = (slice(int(SH * 0.45), int(SH * 0.92)), slice(int(SW * 0.10), int(SW * 0.50)))
MUZZLE = (slice(int(SH * 0.38), int(SH * 0.75)), slice(int(SW * 0.20), int(SW * 0.85)))  # below the horizon: no sky


B = (V[(slice(None),) + MUZZLE] > 185).mean(axis=(1, 2))  # per frame: the share of very bright pixels round the muzzles
WV = V[(slice(None),) + WORLD]


def bright(i):
    return float(B[i])


# the live shots: the take times the magazine went down (the item unchanged)
shots = []
for a, b in zip(rows["L"], rows["L"][1:]):
    if a["item"] == b["item"] and b["ammo"] < a["ammo"] and a["ammo"] >= 0:
        shots.append(b["t"])
print(f"live: {len(rows['L'])} rows, {len(shots)} shot frames")
lt = np.array([r["t"] for r in rows["L"]])
lc = np.array([r["clock"] for r in rows["L"]])
pt = np.array([r["t"] for r in rows["P"]])
pc = np.array([r["clock"] for r in rows["P"]])


def live_vt(t, dl):
    return np.interp(t, lt, lc) - A + dl


def rep_vt(t, dr):
    return np.interp(t, pt, pc) - A + dr


# dl: the shots' frames brightest (a flash within 0.1 s after each round left)
best = (-1, 0.0)
for dl in np.arange(-8.0, 1.0, 1.0 / FPS):
    s = 0.0
    for t in shots:
        i = fr(live_vt(t, dl))
        s += max(bright(j) for j in range(i, min(N, i + max(2, int(0.1 * FPS)))))
    if s > best[0]:
        best = (s, dl)
dl = best[1]
print(f"live anchor: dl {dl:+.3f} s (flash score {best[0]:.3f})")

# dr: the replay's world part against the live one at the same take times
ts = np.arange(max(pt[0], lt[0]) + 0.2, min(pt[-1], lt[-1]) - 0.2, 0.1)
Lw = WV[[fr(live_vt(t, dl)) for t in ts]]
best = (1e9, 0.0)
dr0 = live_vt(lt[-1], dl) + 0.5 - (pc[0] - A)  # H1 comes after the live part in the video
for dr in np.arange(max(-20.0, dr0), 1.0, 1.0 / FPS):
    Rw = WV[[fr(rep_vt(t, dr)) for t in ts]]
    d = float(np.abs(Rw - Lw).mean())
    if d < best[0]:
        best = (d, dr)
dr = best[1]
print(f"replay anchor: dr {dr:+.3f} s (world difference {best[0]:.2f} of 255)")

# per frame of H1 the pair: the gun's difference, the flashes
pairs = []
for t in pt[(pt > lt[0] + 0.05) & (pt < lt[-1] - 0.05)]:
    i, j = fr(live_vt(t, dl)), fr(rep_vt(t, dr))
    pairs.append((t, i, j, float(np.abs(V[i][GUN_R] - V[j][GUN_R]).mean()), float(np.abs(V[i][GUN_L] - V[j][GUN_L]).mean()),
                  float(np.abs(V[i][WORLD] - V[j][WORLD]).mean()), bright(i), bright(j)))
P = np.array([p[3:] for p in pairs])
print(f"pairs {len(pairs)}: gun (right) difference median {np.median(P[:, 0]):.2f}, 90% {np.percentile(P[:, 0], 90):.2f}; "
      f"left {np.median(P[:, 1]):.2f}; world {np.median(P[:, 2]):.2f} (of 255)")
# the same against the live frame 0.25 s later: what a gun in another place looks like
ref = [float(np.abs(V[fr(live_vt(t + 0.25, dl))][GUN_R] - V[j][GUN_R]).mean()) for (t, i, j, *_) in pairs]
print(f"  for scale, the replay's gun against the live one 0.25 s later: median {np.median(ref):.2f}")
thr = 0.01
fl_live = {round(p[0] * FPS) for p in pairs if p[6] > thr}
fl_rep = {round(p[0] * FPS) for p in pairs if p[7] > thr}
both = {k for k in fl_live if k in fl_rep or k - 1 in fl_rep or k + 1 in fl_rep}
print(f"flashes (bright share > {thr}): live {len(fl_live)} frames, replay {len(fl_rep)}, live ones with the replay's within a frame {len(both)}")
with open(out / "pairs.txt", "w") as f:
    f.write("t live_frame replay_frame gun_r gun_l world flash_live flash_replay\n")
    for p in pairs:
        f.write("%.4f %d %d %.2f %.2f %.2f %.4f %.4f\n" % p)


def grab(vt, name, w=640):
    p = out / f"{name}.png"
    subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-threads", "4", "-y", "-ss", f"{max(0, vt):.3f}", "-i", str(video),
                    "-frames:v", "1", "-vf", f"scale={w}:-1", str(p)], check=True)
    return p


def font(size=18):
    for f in ("arial.ttf", "segoeui.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def sheet(cells, cols, name, title):
    ims = [(Image.open(p), lab) for p, lab in cells]
    w, h = ims[0][0].size
    rows_n = (len(ims) + cols - 1) // cols
    S = Image.new("RGB", (cols * w, rows_n * (h + 24) + 34), (20, 20, 20))
    d = ImageDraw.Draw(S)
    d.text((8, 6), title, fill=(255, 255, 255), font=font(20))
    for k, (im, lab) in enumerate(ims):
        x, y = (k % cols) * w, 34 + (k // cols) * (h + 24)
        S.paste(im, (x, y + 24))
        d.text((x + 6, y + 2), lab, fill=(255, 230, 120), font=font(17))
    S.save(out / f"{name}.jpg", quality=88)
    print("sheet", out / f"{name}.jpg")


mt = {k: v[0] for k, v in marks.items() if v[0] is not None}
moments = [("idle", 0.4), ("ak_fire", 0.10), ("ak_fire", 0.55), ("reload", 0.9), ("reload", 2.0), ("ads", 0.8), ("ads_fire", 0.03),
           ("ads_fire", 0.40), ("pistol", 0.6), ("pistol_fire", 0.03), ("dual", 1.2), ("dual_fire", 0.02), ("dual_fire", 0.32),
           ("dual_fire", 0.62)]
cells = []
for name, dt in moments:
    t = (mt.get(name, 0.0) if name != "idle" else 0.0) + dt
    if t > lt[-1] or t > pt[-1]:
        continue
    # the flash frames: of the two neighbours, the brighter in the live video
    i = fr(live_vt(t, dl))
    cells.append((grab(i / FPS, f"live_{name}_{dt:.2f}"), f"live  {name}+{dt:.2f}  t={t:.2f}"))
    cells.append((grab(fr(rep_vt(t, dr)) / FPS, f"rep_{name}_{dt:.2f}"), f"replay H1 (take camera)  t={t:.2f}"))
sheet(cells, 4, "01_live_vs_h1", f"live (left) vs replay H1 on the take's camera (right), same take time; dl {dl:+.2f} dr {dr:+.2f}")

# the flash frames themselves: the brightest live ones and their replay pairs
top = sorted(pairs, key=lambda p: -p[6])[:6]
cells = []
for p in sorted(top):
    cells.append((grab(p[1] / FPS, f"flash_live_{p[0]:.3f}"), f"live flash t={p[0]:.3f} ({p[6]:.3f})"))
    cells.append((grab(p[2] / FPS, f"flash_rep_{p[0]:.3f}"), f"replay t={p[0]:.3f} ({p[7]:.3f})"))
if cells:
    sheet(cells, 4, "02_flashes", "the brightest live muzzle frames (left) and the replay's at the same take time (right)")

# after H1: the parts by their marks' clocks (the replay's anchor; no loading between)
cells = []
for name, off, lab in (("hands_key_off", -0.45, "H4 before G: hands"), ("hands_key_off", 0.0, "H4 G: hands off"),
                       ("hands_key_on", 0.0, "H4 G again: on"), ("hands_lua_off", 0.0, "H4 replay_hands(false)"),
                       ("hands_lua_on", 0.0, "H4 replay_hands(true)"), ("free_cam", 0.0, "H5 free camera: none by default"),
                       ("free_cam_hands", 0.0, "H5 free camera + replay_hands(true)"), ("vision_on", 0.8, "H6 vision on, take camera"),
                       ("vision_on", 1.8, "H6 vision on"), ("export1", 1.2, "H6 vision_export(1)"), ("export2", 1.2, "H6 vision_export(2)"),
                       ("vision_off", 1.0, "end: status line")):
    if name in marks:
        cells.append((grab(marks[name][1] - A + dr + off, f"part_{name}_{off:+.2f}"), lab))
if cells:
    sheet(cells, 4, "03_parts", "H4 hands off/on (G, Lua), H5 another camera, H6 the machine vision")

# H2 (x0.25) and H3 (frame steps) - a few frames each
cells = []
for key, n, step in (("H2", 4, 0.9), ("H3", 4, 0.75)):
    if key in ev:
        for k in range(n):
            cells.append((grab(ev[key] - A + dr + 0.3 + k * step, f"{key}_{k}"), f"{key} +{0.3 + k * step:.2f} s"))
if cells:
    sheet(cells, 4, "04_slow_steps", "H2 the reload at x0.25, H3 frame steps over the two guns' shots")

# H3: the replay paused on each step (a 60th of a second) round the shots, against the live frames round the same shot
by_shot = {}
for r in rows["F"]:
    j = fr(r["clock"] - A + dr + 0.09)  # the middle of the step's 150 ms
    by_shot.setdefault(int(r["shot"]), []).append((int(r["step"]), r["t"], j, bright(j)))
cells, n_live, n_rep, n_both = [], 0, 0, 0
print("shots (H3): replay steps with a flash | live video frames with one (bright share > %.3f)" % thr)
for i in sorted(by_shot):
    t0, item = shot_t.get(i, (by_shot[i][0][1] + 1 / 60, "?"))
    st_ = by_shot[i]
    rep_fl = [k for k, t, j, b in st_ if b > thr]
    i0, i1 = fr(live_vt(t0 - 0.035, dl)), fr(live_vt(t0 + 0.085, dl))
    lv = [(k, bright(k)) for k in range(i0, i1 + 1)]
    live_fl = [k - i0 for k, b in lv if b > thr]
    n_live += bool(live_fl)
    n_rep += bool(rep_fl)
    n_both += bool(live_fl) and bool(rep_fl)
    print(f"  shot {i:2d} t={t0:.3f} {item:18s} replay steps {rep_fl} (of {[k for k, *_ in st_]}) | live {live_fl} of {len(lv)}"
          f"  max live {max(b for _, b in lv):.3f} replay {max(b for *_, b in st_):.3f}")
    kl = max(lv, key=lambda x: x[1])[0]
    kr = max(st_, key=lambda x: x[3])
    if len(cells) < 24:
        cells.append((grab(kl / FPS, f"shot{i:02d}_live"), f"live shot {i} ({item[4:]}) t={t0:.3f}"))
        cells.append((grab(kr[2] / FPS, f"shot{i:02d}_rep"), f"replay step {kr[0]:+d} t={kr[1]:.3f}"))
print(f"shots: {len(by_shot)}; a flash in the live video round {n_live}, on the replay's steps round {n_rep}, both {n_both}")
if cells:
    sheet(cells, 4, "05_shots", "each shot: the brightest live frame round it (left), the brightest replay step round it (right)")

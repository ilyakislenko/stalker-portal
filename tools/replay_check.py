"""Check a `replay` lab take (scripts/pm_replay_test.script, engine E53): contact sheets (live vs the replay's S1 at the
same take time, then each shot S2..S6), the recorded positions against the live ones, per-frame jitter, S6's frame
differences (paused / back x2 / forward). The lab's video drops the frames of every stall (loading, saving and opening
the take), so its time is not the log's: the explosion's flash anchors the live part and S1.
  python tools/replay_check.py _videos/<take>.mp4 _videos/<take>.log _frames/<take>
(the log: copy the newest _lab/appdata/logs/xray_*.log next to the video; Pillow needed, so not with -I)"""
import math
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FF = r"E:\tools\um-local\universal-modder\ffmpeg\bin\ffmpeg.exe"
video, log, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
L = log.read_text(encoding="cp1251", errors="ignore").splitlines()

ev = {}
rows = {"L": [], "P": []}
for l in L:
    i = l.find("REPLAYTEST ")
    if i < 0:
        continue
    m = l[i + 11:]
    if m.startswith(("L ", "P ")):
        tag, rest = m[0], m[2:].split()
        t = float(rest[0][2:])
        pos = {}
        for kv in rest[1:]:
            k, v = kv.split("=")
            if v != "-":
                pos[k] = tuple(map(float, v.split(",")))
        rows[tag].append((t, pos))
        continue
    for key, rx in (("armed", r"armed clock=([\d.]+)"), ("rec", r"rec start clock=([\d.]+)"),
                    ("expl", r"explosion clock=([\d.]+)"), ("stop", r"rec stop clock=([\d.]+)")):
        mm = re.search(rx, m)
        if mm:
            ev[key] = float(mm.group(1))
    mm = re.match(r"(S\d) start clock=([\d.]+) replay_t=([\d.]+)", m)
    if mm:
        ev[mm.group(1)] = (float(mm.group(2)), float(mm.group(3)))
    if m.startswith(("S1 end", "S6 end", "S5 path", "open ", "S7 ", "first shot", "first hit", "bandit ")):
        print(m)
print("events", ev)
A = ev["armed"]


def vt(clock):  # a log clock -> the video's time (the recording starts at "AUTOTEST armed")
    return clock - A


def grab(t, name, w=640):
    p = out / f"{name}.png"
    subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-threads", "4", "-y", "-ss", f"{max(0, t):.3f}", "-i", str(video),
                    "-frames:v", "1", "-vf", f"scale={w}:-1", str(p)], check=True)
    return p


def bright_series(t0, t1, fps=30):  # per frame: the share of very bright pixels (a fireball)
    r = subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-threads", "4", "-ss", f"{max(0, t0):.3f}", "-t", f"{t1 - t0:.3f}",
                        "-i", str(video), "-vf", f"fps={fps},scale=96:54,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True)
    b, n = r.stdout, 96 * 54
    return [(max(0, t0) + k / fps, sum(1 for x in b[k * n:(k + 1) * n] if x > 215) / n) for k in range(len(b) // n)]


def flash(t0, t1):  # the explosion: the biggest rise of the bright share within [t0, t1]
    s = bright_series(t0, t1)
    best = max(range(3, len(s)), key=lambda k: s[k][1] - s[k - 3][1])
    return s[best - 2][0], s[best][1] - s[best - 3][1]


def font(size=18):
    try:
        return ImageFont.truetype("arial.ttf", size)
    except OSError:
        return ImageFont.load_default()


def sheet(cells, cols, name, title):
    ims = [(Image.open(p), lab) for p, lab in cells]
    w, h = ims[0][0].size
    rows_n = (len(ims) + cols - 1) // cols
    S = Image.new("RGB", (cols * w, rows_n * (h + 22) + 30), (20, 20, 20))
    d = ImageDraw.Draw(S)
    d.text((6, 4), title, fill=(255, 255, 255), font=font(20))
    for k, (im, lab) in enumerate(ims):
        x, y = (k % cols) * w, 30 + (k // cols) * (h + 22)
        S.paste(im, (x, y))
        d.text((x + 4, y + h + 2), lab, fill=(230, 230, 120), font=font(16))
    p = out / f"{name}.jpg"
    S.save(p, quality=88)
    print("sheet", p)


texpl = ev["expl"] - ev["rec"]
s1c, s1t = ev["S1"]
# The video is constant 30 fps with the frames of every stall dropped (loading, the take's save and open): its time
# is not the log's. Anchors from the picture: the explosion's flash in the live part and in S1.
lv0, lv1 = vt(ev["rec"]) - 6, vt(ev["stop"]) + 1
live_fl, live_jump = flash(lv0, lv1)
G = ev["expl"] - live_fl  # log clock - video time, from the live flash (the stalls were before it)
rp0, rp1 = s1c + texpl - G - 1.2, s1c + texpl - G + 1.2
rep_fl, rep_jump = flash(rp0, rp1)
print(f"flash: live {live_fl:.3f} s (+{live_jump:.3f}) in {lv0:.1f}..{lv1:.1f}; S1 {rep_fl:.3f} s (+{rep_jump:.3f}) in {rp0:.1f}..{rp1:.1f}")
off = rep_fl - live_fl  # S1's video time - the live video time for the same moment


def rt(clock):  # a log clock in the replay -> video time, anchored on S1's flash
    return rep_fl + (clock - (s1c + texpl))


cells = []
for tau in (0.3, 1.2, 2.2, 3.2, 4.2, 5.4, texpl - 0.25, texpl + 0.05, texpl + 0.25, texpl + 0.6, texpl + 1.5, texpl + 3.0):
    tl = live_fl - texpl + tau
    cells.append((grab(tl, f"live_{tau:.2f}"), f"live  t={tau:.2f}"))
    cells.append((grab(tl + off, f"s1_{tau:.2f}"), f"S1  t={tau:.2f}"))
sheet(cells, 4, "01_live_vs_s1", f"live (left) vs replay S1 (right), same take time; flash live {live_fl:.2f}s S1 {rep_fl:.2f}s")


def small(t):  # a frame as 160x90 grey bytes
    r = subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-threads", "4", "-ss", f"{max(0, t):.3f}", "-i", str(video),
                        "-frames:v", "1", "-vf", "scale=160:90,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True)
    return r.stdout


# live vs S1 in numbers (E53b: the particles should now be the same): the mean grey difference per pair, the best of
# the S1 frame and its neighbours (the anchoring is good to a frame)
pair_d = []
for tau in (0.3, 1.2, 2.2, 3.2, 4.2, 5.4, texpl - 0.25, texpl + 0.05, texpl + 0.25, texpl + 0.6, texpl + 1.5, texpl + 3.0):
    tl = live_fl - texpl + tau
    a = small(tl)
    d = min(sum(abs(x - y) for x, y in zip(a, small(tl + off + o))) / max(1, len(a)) for o in (-1 / 30, 0, 1 / 30))
    pair_d.append((tau, d))
print("live vs S1 grey difference per pair: " + ", ".join(f"t={t:.2f}: {d:.1f}" for t, d in pair_d))
print(f"live vs S1 mean difference {sum(d for _, d in pair_d) / len(pair_d):.2f}; after the explosion "
      f"{sum(d for t, d in pair_d if t > texpl) / max(1, sum(1 for t, _ in pair_d if t > texpl)):.2f}")

shots = [k for k in ("S2", "S3", "S4", "S5", "S6", "S7") if k in ev]
ends = {k: (ev[shots[i + 1]][0] if i + 1 < len(shots) else ev[k][0] + 4.5) for i, k in enumerate(shots)}
for k in shots:
    c0, c1 = rt(ev[k][0]), rt(ends[k])
    n = 12
    cells = [(grab(c0 + (c1 - c0) * (j + 0.5) / n, f"{k}_{j:02d}"), f"{k} +{(c1 - c0) * (j + 0.5) / n:.2f}s") for j in range(n)]
    sheet(cells, 4, f"02_{k}", f"{k}: video {c0:.2f}..{c1:.2f} s")


# positions: the replay's (P, S1) against the live ones (L) at the same take time
def interp(series, t, key):
    lo, hi = 0, len(series) - 1
    if t <= series[0][0] or t >= series[-1][0]:
        return None
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if series[mid][0] <= t:
            lo = mid
        else:
            hi = mid
    (ta, pa), (tb, pb) = series[lo], series[hi]
    if key not in pa or key not in pb:
        return None
    u = (t - ta) / (tb - ta) if tb > ta else 0
    return tuple(a + (b - a) * u for a, b in zip(pa[key], pb[key]))


keys = sorted({k for _, p in rows["L"] for k in p})
print(f"rows: L {len(rows['L'])}, P {len(rows['P'])}")
# the recorded positions against the live ones, on the frames where the object moves (> 0.3 m/s: standing frames
# match trivially), at the best time offset (the replay's clock against the live one, a frame or so)
for key in keys:
    res = []
    for doff in [x / 1000 for x in range(-150, 151, 2)]:
        ds, sp = [], []
        for t, p in rows["P"]:
            if key not in p:
                continue
            q0, q1 = interp(rows["L"], t + doff - 0.02, key), interp(rows["L"], t + doff + 0.02, key)
            q = interp(rows["L"], t + doff, key)
            if q and q0 and q1 and math.dist(q0, q1) / 0.04 > 0.3:
                ds.append(math.dist(p[key], q))
                sp.append(math.dist(q0, q1) / 0.04)
        if ds:
            res.append((sum(ds) / len(ds), doff, sorted(ds), sum(sp) / len(sp)))
    if not res:
        print(f"id {key}: never moves")
        continue
    mean, doff, ds, v = min(res)
    print(f"id {key}: moving {len(ds)} frames (mean {v:.1f} m/s), best offset {doff * 1000:+.0f} ms: deviation mean {mean * 100:.1f} cm, "
          f"median {ds[len(ds) // 2] * 100:.1f}, p95 {ds[int(len(ds) * .95)] * 100:.1f}, max {ds[-1] * 100:.1f} cm")


def jitter(series, key):  # the per-frame second difference, normalised to a 60 fps step: m
    pts = [(t, p[key]) for t, p in series if key in p]
    worst, n = 0.0, 0
    for (t0, a), (t1, b), (t2, c) in zip(pts, pts[1:], pts[2:]):
        if t1 - t0 <= 1e-4 or t2 - t1 <= 1e-4:
            continue
        v1 = [(y - x) / (t1 - t0) for x, y in zip(a, b)]
        v2 = [(y - x) / (t2 - t1) for x, y in zip(b, c)]
        acc = math.dist(v1, v2) / ((t2 - t0) / 2)  # m/s^2
        step = acc / 3600  # what that is as a position error within one 60 fps frame
        worst = max(worst, step)
        n += 1
    return worst, n


for key in keys:
    jl, nl = jitter(rows["L"], key)
    jp, np_ = jitter(rows["P"], key)
    print(f"id {key}: jitter (max 2nd difference per 60 fps frame) live {jl * 100:.2f} cm ({nl}), replay S1 {jp * 100:.2f} cm ({np_})")


def frame_diffs(t0, t1):
    r = subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-threads", "4", "-ss", f"{max(0, t0):.3f}", "-t", f"{t1 - t0:.3f}",
                        "-i", str(video), "-vf", "scale=96:54,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True)
    b, n = r.stdout, 96 * 54
    F = [b[k * n:(k + 1) * n] for k in range(len(b) // n)]
    d = [sum(abs(x - y) for x, y in zip(F[k], F[k - 1])) / n for k in range(1, len(F))]
    return (sum(d) / len(d), max(d)) if d else (0, 0)


if "S6" in ev:
    s6 = rt(ev["S6"][0])
    for name, a, b in (("paused", 0.1, 0.9), ("back x2", 1.1, 2.9), ("forward x1", 3.1, 4.4)):
        m, mx = frame_diffs(s6 + a, s6 + b)
        print(f"S6 {name}: frame-to-frame difference mean {m:.2f}, max {mx:.2f}")
s1m = frame_diffs(rep_fl - texpl + 0.5, rep_fl - texpl + 6.0)
lvm = frame_diffs(live_fl - texpl + 0.5, live_fl - texpl + 6.0)
print(f"frame-to-frame difference 0.5..6 s: live mean {lvm[0]:.2f} max {lvm[1]:.2f}; S1 mean {s1m[0]:.2f} max {s1m[1]:.2f}")

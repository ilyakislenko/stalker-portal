# A lab take's video against its log, by the robot's own shots: the muzzle flashes (bright frames in the lower right
# where the HUD gun's muzzle is) matched to the log's "mark shot_N t=<ms>" lines. Prints the offset: video seconds =
# off + game_ms / 1000, and how well each shot lands.
# Usage: python tools/sync_shots.py <video> <log> [region x0,y0,x1,y1 as fractions]
import re, subprocess, sys
import numpy as np

FF = r"E:\tools\um-local\universal-modder\ffmpeg\bin\ffmpeg.exe"
FPS = 30


def main():
    video, log = sys.argv[1], sys.argv[2]
    x0, y0, x1, y1 = [float(v) for v in (sys.argv[3] if len(sys.argv) > 3 else "0.45,0.35,0.80,0.75").split(",")]
    shots = [int(m.group(1)) for m in re.finditer(r"mark shot_\d+ t=(\d+)", open(log, encoding="utf-8", errors="ignore").read())]
    if not shots:
        sys.exit("no shots in the log")
    w, h = 160, 90
    raw = subprocess.run([FF, "-v", "error", "-i", video, "-vf", f"fps={FPS},scale={w}:{h},format=gray", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)
    reg = fr[:, int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)].mean(axis=(1, 2))
    base = np.convolve(reg, np.ones(15) / 15, mode="same")
    jump = reg - base                                     # a flash: a frame much brighter than its neighbourhood
    best = None
    g = np.array(shots) / 1000.0
    for off in np.arange(-g[0] + 1, len(reg) / FPS - g[0], 1 / FPS):
        idx = np.round((off + g) * FPS).astype(int)
        if idx.min() < 0 or idx.max() >= len(reg):
            continue
        # the flash may land a frame either side of the logged press
        score = sum(max(jump[i - 1:i + 3]) for i in idx)
        if best is None or score > best[0]:
            best = (score, off)
    score, off = best
    print("offset %.3f s (video = %.3f + game_ms/1000), score %.1f" % (off, off, score))
    for k, s in enumerate(shots):
        i = int(round((off + s / 1000) * FPS))
        seg = jump[i - 2:i + 4]
        print("  shot %d game %d -> video %.2f s, flash %s" % (k + 1, s, off + s / 1000, " ".join("%.0f" % v for v in seg)))


main()

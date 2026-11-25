# Finds hard cuts (a teleport, a camera snap) in a lab take: the frames that differ most from the one before.
# A take's sync: the scenario logs "mark tp t=<ms>" at the teleport; its frame here gives video = v + (g - t) / 1000.
# Usage: python tools/find_cut.py <video> [from_s] [to_s] [top]
import subprocess, sys
import numpy as np

FF = r"E:\tools\um-local\universal-modder\ffmpeg\bin\ffmpeg.exe"
FPS = 30


def main():
    v = sys.argv[1]
    t0 = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
    t1 = float(sys.argv[3]) if len(sys.argv) > 3 else t0 + 15
    top = int(sys.argv[4]) if len(sys.argv) > 4 else 5
    w, h = 96, 54
    raw = subprocess.run([FF, "-v", "error", "-ss", str(t0), "-t", str(t1 - t0), "-i", v, "-vf",
                          f"fps={FPS},scale={w}:{h},format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)
    d = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))
    for i in np.argsort(-d)[:top]:
        print("%.3f s  diff %.1f  (mean around %.1f)" % (t0 + (i + 1) / FPS, d[i], np.median(d)))


main()

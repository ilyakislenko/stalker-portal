"""Record a play session on the real profile: the game's window + only the game's sound, from start to exit.

  python -I tools/play_record.py [--save NAME] [--name play_YYYYmmdd_HHMM] [--engine bin_portal]

- the game already running: records that one; otherwise starts <engine>\\xrEngine.exe -nointro on the real profile,
  straight into --save NAME (savedgames\\NAME.sav) or into the main menu
- holds _lab/game.lock while the game runs (no lab take starts over the player's game); moved to _old/ at the end
- when the game exits: stops the recorder and muxes _videos/<name>.mp4 (tools/lab.py's recorder, its A/V fix)
"""
import argparse
import csv
import importlib.util
import io
import json
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("lab", ROOT / "tools" / "lab.py")
lab = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lab)
LOCK = ROOT / "_lab" / "game.lock"


def game_pid():
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq xrEngine.exe", "/FO", "CSV", "/NH"], capture_output=True,
                         text=True, errors="replace").stdout
    for row in csv.reader(io.StringIO(out)):
        if len(row) > 1 and row[0].lower() == "xrengine.exe":
            return int(row[1])
    return None


def tail(p, n=300):
    try:
        return p.read_text(encoding="utf-8", errors="replace").strip()[-n:]
    except OSError:
        return ""


def alive(pid):
    return game_pid() == pid


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default=time.strftime("play_%Y%m%d_%H%M"))
    ap.add_argument("--engine", default="bin_portal")
    ap.add_argument("--save", help="load this save on start (the real profile's savedgames, without .sav)")
    a = ap.parse_args()
    LOCK.parent.mkdir(exist_ok=True)
    try:
        with open(LOCK, "x", encoding="utf-8") as f:
            f.write(f"user playing, recorded by tools/play_record.py ({a.name}) since {time.strftime('%Y-%m-%d %H:%M')}\n")
    except FileExistsError:
        print(f"! {LOCK} is held: {LOCK.read_text(encoding='utf-8', errors='replace').strip()}", flush=True)
        return
    try:
        pid = game_pid()
        if pid is None:
            cmd = [str(lab.GAME / a.engine / "xrEngine.exe"), "-nointro"]
            if a.save:  # as tools/lab.py: "-start" is deferred until the device exists
                cmd += ["-start", f"server({a.save}/single/alife/load)", "client(localhost)"]
            pid = subprocess.Popen(cmd, cwd=str(lab.GAME)).pid
            print(f"started pid {pid}: {' '.join(cmd)}", flush=True)
            time.sleep(15)  # the window and the sound device first
        else:
            print(f"recording the running game, pid {pid}", flush=True)
        lab.VIDEOS.mkdir(exist_ok=True)
        base = str(lab.VIDEOS / a.name)
        rec = None
        rec_log = Path(base + ".rec.log")  # a file, not a pipe: an hour of the recorder's output would fill a pipe and stall it
        for attempt in range(12):
            if not alive(pid):
                break
            with open(rec_log, "w", encoding="utf-8") as lf:
                rec = lab.um("win", "record", "--exe", "xrEngine.exe", "--pid", str(pid), "--out", base,
                             stdin=subprocess.PIPE, stdout=lf, stderr=subprocess.STDOUT)
            time.sleep(5)
            if rec.poll() is None:
                break
            print(f"recorder stopped at once (try {attempt + 1}): {tail(rec_log)}", flush=True)
            rec = None
        if rec is None:
            print("! not recording", flush=True)
            return
        print(f"recording -> {base}.mkv until the game exits", flush=True)
        while alive(pid) and rec.poll() is None:
            time.sleep(2)
        if rec.poll() is None:
            rec.communicate("\n", timeout=120)
        print(tail(rec_log, 600), flush=True)
        meta = json.loads(Path(base + ".json").read_text())
        mux = lab.um("video", "mux", base + ".mkv", base + ".audio.raw", base + ".json", base + ".mp4",
                     "--offset", "%.3f" % (meta.get("audio_offset_s", 0.0) + lab.AV_FIX),
                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        print(mux.communicate(timeout=3600)[0].strip()[-600:], flush=True)
        print(f"--- {base}.mp4", flush=True)
    finally:
        old = ROOT / "_old" / f"game.lock.{a.name}"
        LOCK.replace(old)
        print(f"lock released -> {old}", flush=True)


if __name__ == "__main__":
    main()

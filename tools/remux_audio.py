"""A lab take's sound put back under its picture: the video stream copied as it is, the game-only audio taken from
the recorder's raw file again with the corrected offset (lab.py AV_FIX: the recorder's 0.3 s startup guess was
~0.62 s short, so the sound of takes recorded before 2026-11-17 lags the picture by ~0.6 s; the spread is per take,
up to 0.3 s more: the clip's _scripts/av_sync.py measures a take and calls this with its own fix). The fix used is kept
in the take's json as "av_fix".
Usage: python -I tools/remux_audio.py <take stem> [...] [--fix 0.62]
"""
import json
import subprocess
import sys
from pathlib import Path

V = Path(__file__).resolve().parent.parent / "_videos"
FF = r"E:\tools\um-local\universal-modder\ffmpeg\bin\ffmpeg.exe"
FFPROBE = r"E:\tools\um-local\universal-modder\ffmpeg\bin\ffprobe.exe"
args = sys.argv[1:]
fix = 0.62
if "--fix" in args:
    i = args.index("--fix")
    fix = float(args[i + 1])
    del args[i:i + 2]
for stem in args:
    base = V / stem
    meta = json.loads(base.with_suffix(".json").read_text())
    mp4 = base.with_suffix(".mp4")
    dur = float(subprocess.check_output([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)]).decode())
    start = meta.get("audio_offset_s", 0.0) + fix
    tmp = base.with_name(stem + ".remux.mp4")
    subprocess.run([FF, "-y", "-v", "error", "-i", str(mp4), "-f", meta.get("format", "f32le"), "-ar", str(meta.get("rate", 48000)),
                    "-ac", str(meta.get("channels", 2)), "-ss", "%.3f" % max(0.0, start), "-i", meta["audio"],
                    "-map", "0:v", "-map", "1:a", "-t", "%.3f" % dur, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(tmp)], check=True)
    tmp.replace(mp4)
    meta["av_fix"] = fix  # (the clip's av_sync.py measures against it next time)
    base.with_suffix(".json").write_text(json.dumps(meta, indent=1))
    print("%s: audio from %.3f s of the raw (was %.3f)" % (stem, start, meta.get("audio_offset_s", 0.0)))

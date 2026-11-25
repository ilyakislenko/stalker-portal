"""The reboot's sounds (engine E74, scripts\\pm_reboot.script), synthesized - the user's style: brutal machine noise,
heavy, no cute beeps (the series' own synths in E:\\видео\\stalker_t800_atp\\_scripts\\charge_sfx.py are the model).

  pm_reboot_fail.ogg     the death: an electrical short (a zap, crackle), the servos winding down 950 -> 55 Hz with
                         their gears grinding, the body slamming into the ground at 0.95 s (a sub thump, a metal clank,
                         gravel), the last hum dying out with a tick or two.  ~2.7 s
  pm_reboot_relay_1..3   a heavy contactor slamming shut (each boot line).  0.35 s
  pm_reboot_hum.ogg      the power-up: a sub swelling 26 -> 56 Hz under a driven 50 Hz transformer buzz, a whine
                         climbing 60 -> 420 Hz, crackle thickening.  6.5 s
  pm_reboot_servo_1..3   a servo with its gear train: a driven whine with harmonics and gear mesh, grinding, a stop
                         click (the twitches, the actuator test).  0.6-0.9 s
  pm_reboot_zoom.ogg     the optics' small servo zooming.  0.45 s
  pm_reboot_rise.ogg     getting up, timed to the engine's 2.4 s rise: a jolt and a clank, two pushes of servos and
                         hydraulics, the long climb to standing, the foot coming down.  2.7 s
  pm_reboot_online.ogg   systems back: a sub drop, a crack, a short buzz, a distant clank.  1.6 s
Into _gen/gamedata/sounds/portal_mod/reboot/ (mono 44.1 kHz Vorbis; tools/deploy.py installs _gen). numpy + ffmpeg.
python tools/reboot_sfx.py   (plain python: numpy is in the user site)
"""
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "_gen" / "gamedata" / "sounds" / "portal_mod" / "reboot"
FFMPEG = Path(r"E:\tools\um-local\universal-modder\ffmpeg\bin\ffmpeg.exe")
SR = 44100
rs = np.random.RandomState(74)


# ---------------------------------------------------------------- building blocks
def T(dur):
    return np.arange(int(dur * SR)) / SR


def spectral(x, gain_fn):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X * gain_fn(f), len(x))


def lowpass(x, fc, order=2):
    return spectral(x, lambda f: 1 / np.sqrt(1 + (f / fc) ** (2 * order)))


def highpass(x, fc, order=2):
    return spectral(x, lambda f: 1 / np.sqrt(1 + (fc / np.maximum(f, 1e-3)) ** (2 * order)))


def bandpass(x, f1, f2, order=2):
    return highpass(lowpass(x, f2, order), f1, order)


def env(t, pts):
    a = np.array(pts, dtype=float)
    return np.interp(t, a[:, 0], a[:, 1])


def phase(freq):
    return 2 * np.pi * np.cumsum(freq) / SR


def saw(ph):
    return 2 * ((ph / (2 * np.pi)) % 1) - 1


def noise(n):
    return rs.uniform(-1, 1, n)


def place(dst, src, at):
    i = int(at * SR)
    n = min(len(src), len(dst) - i)
    if n > 0:
        dst[i:i + n] += src[:n]
    return dst


def decay(t, tau):
    return np.exp(-t / tau)


def clicks(dur, count, t0, t1, shape=1.0, amp=1.0, hp=1500):
    """sparse sharp electrical clicks between t0 and t1 (denser toward t0 for shape > 1)"""
    x = np.zeros(int(dur * SR))
    for _ in range(count):
        at = t0 + (t1 - t0) * rs.uniform() ** shape
        n = int(rs.uniform(0.0006, 0.004) * SR)
        c = noise(n) * np.exp(-np.arange(n) / (n / 4)) * amp * rs.uniform(0.3, 1)
        place(x, c, at)
    return highpass(x, hp)


def metal(dur, partials, taus, amps, t_strike=0.0):
    t = T(dur)
    x = np.zeros_like(t)
    for f, tau, a in zip(partials, taus, amps):
        tt = np.maximum(t - t_strike, 0)
        x += a * np.sin(2 * np.pi * f * tt + rs.uniform(0, 6.28)) * decay(tt, tau) * (t >= t_strike)
    return x


def thump(dur, f0, f1, tau, t_at=0.0):
    t = T(dur)
    tt = np.maximum(t - t_at, 0)
    f = f1 + (f0 - f1) * np.exp(-tt / (tau * 0.5))
    return np.sin(phase(f)) * decay(tt, tau) * (t >= t_at)


def servo(dur, f0, f1, seed_amp=1.0, grind=0.5, rise=0.08, fall=0.1, mesh=3.7):
    """a servo motor and its gears: driven harmonics with the gear mesh, grinding noise, pitch up - hold - down"""
    t = T(dur)
    f = env(t, [(0, f0 * 0.55), (rise, f0), (dur - fall, f1), (dur, f1 * 0.7)])
    ph = phase(f)
    tone = sum(np.sin(k * ph) / k ** 0.75 for k in range(1, 9))
    gm = np.sin(mesh * ph) * (0.5 + 0.5 * lowpass(noise(len(t)), 60))
    gr = bandpass(noise(len(t)), 900, 4200) * (0.55 + 0.45 * np.sin(phase(np.full(len(t), 37.0)))) * grind
    x = np.tanh(1.8 * (tone * 0.5 + gm * 0.35)) + gr
    x = lowpass(x, 6500)
    e = env(t, [(0, 0), (0.025, 1), (dur - fall, 0.85), (dur, 0)])
    return x * e * seed_amp


def relay(dur=0.35, pitch=1.0):
    t = T(dur)
    x = np.zeros_like(t)
    n = int(0.004 * SR)
    place(x, highpass(noise(n), 900) * np.exp(-np.arange(n) / (n / 5)), 0.0)
    place(x, highpass(noise(n), 900) * np.exp(-np.arange(n) / (n / 5)) * 0.45, 0.013)  # the contact's bounce
    x += 0.9 * thump(dur, 160 * pitch, 80 * pitch, 0.05)
    x += 0.5 * thump(dur, 220 * pitch, 140 * pitch, 0.03)
    x += metal(dur, [1870 * pitch, 2730 * pitch, 4110 * pitch], [0.05, 0.035, 0.02], [0.25, 0.18, 0.1])
    return np.tanh(1.6 * x)


def finish(x, peak=0.89):
    x = x - np.mean(x)
    n = int(0.004 * SR)
    x[:n] *= np.linspace(0, 1, n)
    x[-n:] *= np.linspace(1, 0, n)
    m = np.max(np.abs(x))
    return x * (peak / m) if m > 0 else x


def write(name, x):
    OUT.mkdir(parents=True, exist_ok=True)
    data = (np.clip(finish(x), -1, 1) * 32767).astype("<i2").tobytes()
    with tempfile.TemporaryDirectory() as td:
        wav = Path(td) / "a.wav"
        with wave.open(str(wav), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(data)
        subprocess.run([str(FFMPEG), "-v", "error", "-y", "-i", str(wav), "-c:a", "libvorbis", "-q:a", "6", str(OUT / f"{name}.ogg")], check=True)
    print(OUT / f"{name}.ogg", f"{len(x) / SR:.2f} s")


# ---------------------------------------------------------------- the sounds
def s_fail():
    L, IMP = 2.7, 0.95
    t = T(L)
    x = np.zeros_like(t)
    # the short: a driven saw zap and a burst of crackle
    zap = np.tanh(4 * (saw(phase(env(t, [(0, 140), (0.18, 70)]))) + 0.5 * bandpass(noise(len(t)), 1200, 7000)))
    x += 0.9 * zap * env(t, [(0, 0), (0.005, 1), (0.05, 0.7), (0.2, 0)])
    x += 0.8 * clicks(L, 90, 0.0, 0.7, shape=2.2, amp=1.0)
    # the servos winding down, gears grinding
    up = np.clip(t / 1.15, 0, 1)
    f = 950 * (55 / 950) ** (up ** 0.8)
    ph = phase(f)
    wh = np.tanh(2.2 * (saw(ph) + 0.6 * saw(ph * 1.012 + 1.1) + 0.4 * np.sin(3.7 * ph)))
    grind = 0.6 + 0.4 * lowpass(noise(len(t)), 45) * 3
    x += 0.45 * lowpass(wh, 3800) * grind * env(t, [(0, 0), (0.04, 1), (0.8, 0.7), (1.25, 0)])
    # the body into the ground
    x += 1.3 * thump(L, 95, 38, 0.24, IMP)
    x += 0.9 * metal(L, [173, 412, 688, 1163, 1921, 2650], [0.45, 0.32, 0.22, 0.15, 0.09, 0.06], [0.5, 0.45, 0.35, 0.25, 0.18, 0.1], IMP)
    tr = np.zeros_like(t)
    n = int(0.015 * SR)
    place(tr, highpass(noise(n), 700) * np.exp(-np.arange(n) / (n / 4)), IMP)
    x += 1.0 * tr
    grav = np.zeros_like(t)
    for _ in range(60):
        at = IMP + rs.uniform(0, 0.55) ** 1.6
        n = int(rs.uniform(0.004, 0.02) * SR)
        place(grav, noise(n) * np.exp(-np.arange(n) / (n / 3)) * rs.uniform(0.1, 0.6), at)
    x += 0.7 * bandpass(grav, 300, 2600)
    # the last hum dying, ticks
    hum = np.tanh(2 * np.sin(phase(np.full(len(t), 50.0)))) + 0.4 * np.sin(phase(np.full(len(t), 100.0)))
    x += 0.22 * lowpass(hum, 700) * env(t, [(0, 0), (1.0, 0), (1.15, 1), (2.6, 0)])
    x += 0.35 * clicks(L, 3, 1.4, 2.3, amp=1.0, hp=2000)
    return x


def s_hum():
    L = 6.5
    t = T(L)
    up = np.clip(t / 6.0, 0, 1)
    sub = np.sin(phase(26 + 30 * up ** 1.3)) * (up ** 0.8) * 0.9
    buzz = lowpass(np.tanh(3 * np.sin(phase(48 + 4 * up))) + 0.5 * np.tanh(2 * np.sin(phase(2 * (48 + 4 * up)))), 1600) * (0.15 + 0.35 * up)
    wf = 60 * 7 ** (up ** 1.5)
    ph = phase(wf)
    whine = lowpass(np.tanh(2 * (saw(ph) + 0.5 * saw(ph * 1.007 + 0.7))), 3000) * 0.28 * up ** 1.5
    cr = clicks(L, 220, 0.3, 6.4, shape=0.6, amp=1.0) * (0.2 + 0.8 * up)
    x = sub + buzz + whine + 0.35 * cr
    return x * env(t, [(0, 0), (0.4, 1), (6.1, 1), (6.5, 0)])


def s_servo(i):
    f0, f1, dur = [(240, 300, 0.7), (190, 260, 0.85), (300, 220, 0.6)][i]
    x = servo(dur, f0, f1, grind=0.6)
    c = relay(0.2, pitch=1.4) * 0.35
    out = np.zeros(int((dur + 0.2) * SR))
    place(out, x, 0)
    place(out, c, dur - 0.03)
    return out


def s_zoom():
    x = servo(0.4, 1100, 1600, grind=0.25, rise=0.05, fall=0.06, mesh=2.3) * 0.6
    out = np.zeros(int(0.45 * SR))
    place(out, x, 0.0)
    place(out, relay(0.12, pitch=2.2) * 0.25, 0.36)
    return out


def s_rise():
    L = 2.7
    x = np.zeros(int(L * SR))
    # the jolt
    place(x, servo(0.28, 200, 260, grind=0.7) * 0.8, 0.0)
    place(x, metal(0.4, [260, 610, 1240], [0.2, 0.12, 0.06], [0.5, 0.35, 0.2]) * 0.8, 0.02)
    # the first push: servos and the hydraulics' hiss
    place(x, servo(0.45, 170, 260, grind=0.6) * 0.9, 0.42)
    place(x, bandpass(noise(int(0.45 * SR)), 2000, 6500) * env(T(0.45), [(0, 0), (0.1, 0.25), (0.45, 0)]), 0.42)
    place(x, relay(0.25, pitch=0.8) * 0.4, 0.85)
    # up onto the knees
    place(x, servo(0.4, 190, 300, grind=0.6) * 0.9, 0.93)
    place(x, metal(0.5, [140, 330, 720], [0.25, 0.15, 0.08], [0.6, 0.4, 0.2]) * 0.7, 1.3)
    # the long climb to standing
    big = servo(0.7, 120, 240, grind=0.8, rise=0.15, fall=0.12)
    big += 0.5 * np.sin(phase(env(T(0.7), [(0, 40), (0.7, 70)]))) * env(T(0.7), [(0, 0), (0.2, 1), (0.7, 0)])
    place(x, big * 1.1, 1.52)
    place(x, bandpass(noise(int(0.6 * SR)), 1800, 6000) * env(T(0.6), [(0, 0), (0.2, 0.3), (0.6, 0)]), 1.55)
    # the foot down
    place(x, thump(0.5, 90, 45, 0.15) * 1.2, 2.2)
    place(x, metal(0.5, [180, 430, 900, 1700], [0.3, 0.2, 0.1, 0.05], [0.4, 0.35, 0.2, 0.1]) * 0.8, 2.2)
    return x


def s_online():
    L = 1.6
    t = T(L)
    x = 1.2 * thump(L, 90, 34, 0.5, 0.0)
    n = int(0.03 * SR)
    cr = np.zeros_like(t)
    place(cr, highpass(noise(n), 1500) * np.exp(-np.arange(n) / (n / 3)), 0.0)
    x += cr
    x += 0.3 * lowpass(np.tanh(3 * np.sin(phase(np.full(len(t), 50.0)))), 1200) * env(t, [(0, 0), (0.02, 1), (0.35, 0.6), (0.6, 0)])
    x += 0.4 * clicks(L, 30, 0.0, 0.4, shape=2, amp=1.0)
    x += 0.4 * metal(L, [120, 287, 515], [0.5, 0.35, 0.2], [0.5, 0.35, 0.2], 0.12)
    return x


def main():
    write("pm_reboot_fail", s_fail())
    for i in range(3):
        write(f"pm_reboot_relay_{i + 1}", relay(0.35, pitch=[1.0, 0.85, 1.15][i]))
    write("pm_reboot_hum", s_hum())
    for i in range(3):
        write(f"pm_reboot_servo_{i + 1}", s_servo(i))
    write("pm_reboot_zoom", s_zoom())
    write("pm_reboot_rise", s_rise())
    write("pm_reboot_online", s_online())


if __name__ == "__main__":
    main()

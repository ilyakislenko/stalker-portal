# Per-frame jitter of a lab take, by phase (between marks), from its "T800 F" rows: the camera's step and turn, the
# actor's step, a tracked NPC's head step - camera cuts ("mark cam_*", "pop") left out. A body held by a teleport every
# frame against the engine shows as 0.5-1 m steps. Usage: python -I tools/jitter_check.py _videos/<take>.log [npc id]
import re, math, sys
L = open(sys.argv[1], encoding="utf-8", errors="ignore").read().splitlines()
npc = sys.argv[2] if len(sys.argv) > 2 else None
rows, marks = [], []
for l in L:
    i = l.find("T800 F ")
    if i >= 0:
        p = l[i + 7:].split(" | "); h = p[0].split(); a = p[-1].split()
        n = [q.split() for q in p[1:] if npc and q.split()[0] == npc]
        rows.append((int(h[0]), tuple(map(float, h[1:4])), tuple(map(float, h[4:7])), tuple(map(float, a[1:4])),
                     tuple(map(float, n[0][4:7])) if n else None))
    m = re.search(r"T800 mark (\w+) t=(\d+)", l)
    if m: marks.append((int(m.group(2)), m.group(1)))
cuts = [t for t, n in marks if n.startswith("cam_")] + [t for t, n in marks if n == "pop"]
def ph(t):
    c = [n for tt, n in marks if tt <= t and n != "smash" and not n.startswith("cam_")]
    return c[-1] if c else "-"
big = {}
for a, b in zip(rows, rows[1:]):
    if any(a[0] - 20 <= c <= b[0] + 20 for c in cuts): continue
    dp = math.dist(a[1], b[1]); dd = math.degrees(math.acos(max(-1, min(1, sum(x * y for x, y in zip(a[2], b[2]))))))
    da = math.dist(a[3], b[3]); dn = math.dist(a[4], b[4]) if a[4] and b[4] else 0
    s = big.setdefault(ph(b[0]), [0, 0, 0, 0, 0])
    s[0] = max(s[0], dp); s[1] = max(s[1], dd); s[2] = max(s[2], da); s[3] = max(s[3], dn); s[4] += 1
for k, v in big.items():
    print("%-10s %4d fr  cam step %.3f m  turn %5.1f deg  body %.3f m  npc head %.3f m" % (k, v[4], v[0], v[1], v[2], v[3]))

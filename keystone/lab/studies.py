"""What is still to be studied for a set of aims, from ents/costs.txt less ents/known.txt: units, packs of each kind, lab hours. python3.12 keystone/lab/studies.py AIM ... [-- KNOWN ...]"""
import os, sys
from collections import Counter
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T = {}
for l in open(H + "/ents/costs.txt"):
    n, u, s, p, q = [a.strip() for a in l[2:].rstrip("\n").split("|")]; T[n] = (int(float(u)), int(s), dict((a.split(":")[0], int(a.split(":")[1])) for a in p.split()), q.split())
a = sys.argv[1:]; aims, more = (a[:a.index("--")], a[a.index("--") + 1:]) if "--" in a else (a, [])
known = set(open(H + "/ents/known.txt").read().split()) | set(more); need, todo = [], list(aims)
while todo:
    n = todo.pop()
    if n in known or n in need: continue
    need.append(n); todo += T[n][3]
P, sec = Counter(), 0
for n in sorted(need, key=lambda n: (len(T[n][2]), T[n][0])):
    u, s, p, _ = T[n]; print(f"{n:42} {u:6} x {s:3} s  {' '.join(p)}")
    for k, c in p.items(): P[k] += c * u
    sec += u * s if p else 0
print("packs:", dict(P.most_common())); print("lab seconds:", sec, "| 20 labs at speed 1.5:", round(sec / 30 / 3600, 1), "h")

"""What stands on Nauvis before a rocket flies, of things that only packs from above unlock: no more of each than the kit brought. A ghost of one more waits for ever, and what
waits for that file with it. A file counts as early unless its line comes after `when research TECH` (or `when built orbit`) in its own block or in one round it.
python lab/early.py"""
import json, os, re, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
HOME = {f"{n}-science-pack" for n in ("automation", "logistic", "chemical", "military", "production", "utility")}
TECH = json.load(open(os.path.join(HERE, "..", "fk", "facts", "data", "research.json"), encoding="utf8"))["technologies"]
known = set()
while True:
    more = {n for n, t in TECH.items() if n not in known and set(t.get("prerequisites", ())) <= known and (not t.get("unit") or set(t["unit"]["ingredients"]) <= HOME)
            and not n.startswith("planet-") and n != "space-science-pack"}
    if not more:
        break
    known |= more
open_, shut = set(), {}
for n, t in TECH.items():
    for r in t.get("unlocks", ()):
        open_.add(r) if n in known else shut.setdefault(r, n)
shut = {r: n for r, n in shut.items() if r not in open_}
kit = Counter()
for n, c in re.findall(r"\{'([\w-]+)', (\d+)\}", open(os.path.join(HERE, "..", "fk", "library", "kit", "kickoff.lua"), encoding="utf8").read()):
    kit[n] += int(c)
at, stack = {}, [[False, []]]                  # stack of blocks: is it late by now, what it pasted
for i, line in enumerate(open(os.path.join(HERE, "spine.plan"), encoding="utf8"), 1):
    code = line.split("#")[0]
    w = re.search(r"\bwhen (.*?)(?: do |$)", code.strip())
    late = w and (re.search(r"\bbuilt orbit\b", w[1]) or any(t not in known for t in re.findall(r"research ([\w-]+)", w[1])))
    if late and " do " not in code:
        stack[-1][0] = True
    m = re.search(r"paste out/([\w.]+)\.fkp @0,0 ghosts\s*$", code)
    if m and not late and not any(s[0] for s in stack):
        for k, e in (lay := read_layout(os.path.join(OUT, m[1] + ".fkp"))).entities.items():
            if e.name in shut and not k.startswith("+stands"):
                at[e.name, tuple(lay.xy(e))] = m[1], i
    for d in re.findall(r"decon (-?\d+),(-?\d+),(-?\d+),(-?\d+)\s*$", code):
        x0, y0, x1, y1 = map(int, d)
        for k in [k for k in at if min(x0, x1) <= k[1][0] <= max(x0, x1) and min(y0, y1) <= k[1][1] <= max(y0, y1)]:
            del at[k]
    for c in code:
        if c in "([":
            stack.append([stack[-1][0], []])
        elif c in ")]" and len(stack) > 1:
            stack.pop()
for d in re.findall(r"decon (-?\d+),(-?\d+),(-?\d+),(-?\d+)", open(os.path.join(HERE, "spine.plan"), encoding="utf8").read()):
    x0, y0, x1, y1 = map(int, d)                # scaffold a trigger pastes, further down in the plan than the line that takes it out
    for k in [k for k in at if at[k][0] in SCAFFOLD and min(x0, x1) <= k[1][0] <= max(x0, x1) and min(y0, y1) <= k[1][1] <= max(y0, y1)]:
        del at[k]
want = Counter(k[0] for k in at)
bad = 0
for n, c in want.items():
    files = Counter(f"{f} (line {i})" for (m, _), (f, i) in at.items() if m == n)
    bad += c > kit[n]
    print(f"   {n} ({shut[n]}): {c} wanted, the kit has {kit[n]}: " + ", ".join(f"{f} {k}" for f, k in files.items()))
print("  ", bad, "things more than the kit has")

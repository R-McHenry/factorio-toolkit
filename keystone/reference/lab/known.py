"""Does the joined plan research what its machines are told to make, and what its layouts are built of? Reads keystone/run.plan, every layout it pastes, and ents/unlocks.txt (lua/unlocks.lua, read from the game).
python3.12 keystone/lab/known.py     prints what nothing in the plan opens"""
import os, re
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T, by = {}, {}
for l in open(H + "/ents/unlocks.txt"):
    if l.startswith("START"): start = set(l.split()[1:]); continue
    n, pre, rec = [q.strip() for q in l[2:].rstrip("\n").split("|")]; T[n] = pre.split()
    for r in rec.split(): by.setdefault(r, set()).add(n)
t = open(H + "/run.plan").read(); asked = set()
for m in re.finditer(r"\bresearch ((?:[a-z0-9-]+ ?)+)", t):
    if not re.search(r"when [^\n]*$", t[t.rfind("\n", 0, m.start()) + 1:m.start()]) or " do " in t[t.rfind("\n", 0, m.start()) + 1:m.start()]: asked |= set(m[1].split())
for m in re.finditer(r"first\.lua ([^\n#]*)", t): asked |= set(m[1].split())
done, todo = set(), [q for q in asked if q in T]
while todo:
    q = todo.pop()
    if q not in done: done.add(q); todo += T[q]
known = lambda r: r in start or by.get(r, set()) & done
use = {r: "a machine is set to it" for r in re.findall(r"\brecipe @\S+ \S+ (\S+)", t)}
for f in set(re.findall(r"paste (\S+\.fkp)", t)):
    for l in open(os.path.join(H, f)):
        w = l.split()
        if l.startswith("e "): use.setdefault(w[2], f); [use.setdefault(q[7:], f) for q in w if q.startswith("recipe=")]
print("asked for by name:", len(asked), "with all before them:", len(done))
for r, why in sorted(use.items()):
    if (r in by or r in start) and not known(r): print(" ", r, "| opened by", " or ".join(by[r]), "|", why)

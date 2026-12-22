"""Walks spine.plan's pastes and decons in the order they are written, on paper, and says where a paste lands on
something else that still stands, puts back what a decon took, leaves poles with no way to the plant, or waits for
something no standing roboport's robots reach.
    python check_plan.py"""
import re
from base import *
stand = {}                       # cell -> (name, origin, file)
at = {}                          # (name, origin) -> cells
joined = set()                   # pole pairs, by origin
taken = {}                       # (name, origin) a decon has taken -> its direction
lost = set()                     # poles already reported as joined to nothing


dim = set()          # roboports told of already
waits = {}           # a pasted file -> what of it no robot has reached yet
label = {}           # a step's name -> the file it pastes


def dark():
    """The poles that no copper path joins to the plant's."""
    poles = {stand[c][1] for c in stand if stand[c][0] in REACHES}
    seen, todo = set(), [(-12, -4)]
    near = {}
    for a, b in joined:
        near.setdefault(a, []).append(b)
        near.setdefault(b, []).append(a)
    while todo:
        q = todo.pop()
        if q in poles and q not in seen:
            seen.add(q)
            todo += near.get(q, [])
    return poles - seen


def put(f):
    lay, hits = read_layout(os.path.join(HERE, "out", f)), {}
    mine = {tuple(lay.xy(e)): e.name for e in lay.entities.values() if is_pole(e)}
    old = {v[1]: v[0] for v in stand.values() if v[0] in REACHES}
    again = {}
    for e in lay.entities.values():
        me = (e.name, tuple(lay.xy(e)))
        if me in taken and taken.pop(me) == lay.dir(e):
            again.setdefault(e.name, []).append(me[1])
    for n, cs in again.items():
        print(f"{f}: puts back what a decon took, as it was (`when built` on it waits for good): {n} {sorted(cs)[:6]} ({len(cs)})")
    wired = {tuple(lay.xy(lay.entities[k])) for w in lay.wires if w.colour == "copper" for k in (w.a, w.b)}
    for a, n in mine.items():        # a new pole with no wire in its file joins the poles in reach
        if a not in old and a not in wired:
            joined.update((a, b) for b, m in old.items() if b not in mine
                          and (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 <= min(REACHES[n], REACHES[m]) ** 2)
    for k, e in lay.entities.items():
        me = (e.name, tuple(lay.xy(e)))
        cs = [tuple(c) for c in lay.cells(CAT, e)]
        for c in cs:
            old = stand.get(c)
            if old and old[:2] != me and not ("belt" in e.name and "belt" in old[0] and CAT.size(e.name) == CAT.size(old[0])
                                              and not ("underground" in old[0] and "underground" not in e.name)):
                hits.setdefault((old[2], old[0], e.name), []).append(c)
        for c in cs:
            stand[c] = me + (stand[c][2] if c in stand and stand[c][:2] == me else f, lay.dir(e))
        at[me] = cs
    joined.update((tuple(lay.xy(lay.entities[w.a])), tuple(lay.xy(lay.entities[w.b]))) for w in lay.wires
                  if w.colour == "copper" and is_pole(lay.entities[w.a]) and is_pole(lay.entities[w.b]))
    for (src, old, new), cs in hits.items():
        print(f"{f}: {new} on {old} of {src} at {sorted(set(cs))[:4]} ({len(set(cs))} cells)")


def take(x0, y0, x1, y1):
    gone = {stand[c][:2] for c in rect(x0, y0, x1, y1) if c in stand}
    poles = {xy for n, xy in gone if n.endswith("electric-pole")}
    taken.update({stand[c][:2]: stand[c][3] for c in rect(x0, y0, x1, y1) if c in stand})
    joined.difference_update([(a, b) for a, b in joined if a in poles or b in poles])
    for me in gone:
        for c in at[me]:
            if c in stand and stand[c][:2] == me:
                del stand[c]


def beyond(f):
    """What a file adds that is out of the construction reach of the roboports that stand, linked to the first or the middle one."""
    lay = read_layout(os.path.join(HERE, "out", f))
    return reach({tuple(lay.xy(e)) for e in lay.entities.values()} - {v[1] for v in stand.values()})


def reach(ps):
    every = {v[1] for v in stand.values() if v[0] == "roboport"}
    ports, todo = set(), [p for p in ((8, 8), (97, 100)) if p in every]
    while todo:
        q = todo.pop()
        if q not in ports:
            ports.add(q)
            todo += [r for r in every if abs(r[0] - q[0]) <= 50 and abs(r[1] - q[1]) <= 50]
    return {p for p in ps if not any(-55 <= p[0] - x < 55 and -55 <= p[1] - y < 55 for x, y in ports)}


put("kit.fkp")
for line in open(os.path.join(HERE, "spine.plan")):
    line = line.split("#")[0]
    if re.search(r" on (platform-\d+|vulcanus|fulgora|gleba|aquilo)\b", line):
        continue
    if re.match(r"\s*(when|at|on|\]|\))", line) and dark() - lost:
        print(f"before `{line.strip()[:60]}`: no power at the poles {sorted(dark() - lost)[:8]} ({len(dark() - lost)})")
        lost |= dark()
        for (x, y) in sorted({v[1] for v in stand.values() if v[0] == "roboport"}):
            near = [(p, REACHES[n]) for n, p in {v[:2] for v in stand.values()} if n in REACHES]
            fed = [p for p, r in near if abs(p[0] - x) <= 6 and abs(p[1] - y) <= 6]
            if fed and all(p in lost for p in fed) and (x, y) not in dim:
                dim.add((x, y))
                print(f"before `{line.strip()[:60]}`: ROBOPORT WITH NO POWER at {(x, y)}")
    label.update(re.findall(r"(\w+): paste out/(\S+\.fkp)", line))
    for n in re.findall(r"built (\w+)", line):
        far = beyond(label[n]) if n in label and not line.startswith("on ") else []
        if far:
            print(f"`{line.strip()[:60]}` waits for {n}: OUT OF REACH {sorted(far)[:5]} ({len(far)})")
    for m in re.finditer(r"paste out/(\S+\.fkp) @0,0|decon (-?\d+),(-?\d+),(-?\d+),(-?\d+)", line):
        if not m[1]:
            take(*map(int, m.groups()[1:]))
            continue
        far = set(beyond(m[1]))
        put(m[1])
        waits[m[1]] = far
        if "roboport" in open(os.path.join(HERE, "out", m[1])).read():
            for f in waits:
                waits[f] &= reach(waits[f])
for f, far in waits.items():
    if far:
        print(f"{f}: no roboport ever reaches {sorted(far)[:5]} ({len(far)})")
print(len(at), "entities at the end")

# every logistic chest within some port's store, at the end
PORTS = {v[1] for v in stand.values() if v[0] == "roboport"}
for n, (x, y), f in sorted({v[:3] for v in stand.values() if v[0] in ("requester-chest", "passive-provider-chest", "storage-chest", "buffer-chest")}):
    if not any(px - 25 <= x < px + 25 and py - 25 <= y < py + 25 for px, py in PORTS):
        print(f"{f}: {n} ({x},{y}) lies in no roboport's store")

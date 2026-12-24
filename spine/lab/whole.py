"""A planet's files in the order the plan pastes them: python lab/whole.py FILE ... After each: are its poles one grid, its roboports one network,
and can each piece be set by a port that already has its power (walking out from the first file's port)?
python lab/whole.py PLANET: the same for all that spine.plan pastes there, at once and again by the time of each port, on Nauvis walking out from the ports by the smelters and the mall."""
import sys, os, subprocess
if "--one" not in sys.argv:
    for n in range(1, len(sys.argv)):
        print(sys.argv[n], flush=True)
        subprocess.run([sys.executable, __file__, "--one", *sys.argv[1:n + 1]])
    sys.exit()
sys.argv.remove("--one")
HOME, ALL = (), sys.argv[1:] and sys.argv[1] in ("nauvis", "vulcanus", "fulgora", "gleba", "aquilo") and len(sys.argv) == 2
if ALL:
    import re
    on = "" if sys.argv[1] == "nauvis" else " on " + sys.argv[1]
    if not on:
        HOME = ((97, 50), (97, 100), (73, 150), (137, 125), (-60, 5))        # the last beside the plant the game begins with, whose poles are in no file
    text = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "spine.plan"), encoding="utf8").read()
    sys.argv[1:] = dict.fromkeys(m for l in text.splitlines() for m in re.findall(r"paste out/([\w.]+)\.fkp @0,0 ghosts" + on + r"\s*$", l.split("#")[0]))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
REACH = {"big-electric-pole": (2, 32), "medium-electric-pole": (3.5, 9), "small-electric-pole": (2.5, 7.5), "substation": (9, 18)}
at, link, ports, things, born, tied, told = {}, {}, [], [], {}, {}, []       # the last two: the file that brings a port, a wire
for f in sys.argv[1:]:
    l = read_layout(os.path.join(OUT, f + ".fkp"))
    key = {}
    for k, e in l.entities.items():
        p = tuple(l.xy(e))
        key[k] = (e.name, p)
        things.append((e.name, p, l.cells(CAT, e)))
        if str(e.attr("connect_to_logistic_network")).lower() == "true":
            told.append((e.name, p, f))
        if is_pole(e):
            at.setdefault((e.name, p), f)
            link.setdefault((e.name, p), set())
        if e.name == "roboport":
            ports.append(p); born.setdefault(p, f)
    for w in l.wires:
        a, b = key.get(w.a), key.get(w.b)
        if a in at and b in at:
            if joins_to(*a, *b):
                link[a].add(b); link[b].add(a); tied.setdefault(frozenset((a, b)), f)
            else:
                print(f"a wire the game refuses in {f}: {a[0]} {a[1]} to {b[0]} {b[1]}, {apart(*a, *b):.1f}")
todo, nets = set(at), []
while todo:
    seen, go = set(), [next(iter(todo))]
    while go:
        c = go.pop()
        if c not in seen:
            seen.add(c); go += link[c]
    nets.append(seen); todo -= seen
nets.sort(key=len, reverse=True)
print(len(nets), "grids:", *[f"{len(n)} poles" + (f" ({', '.join(sorted({at[p] for p in n}))} at {sorted(p for _, p in n)[:2]})" if i else "") for i, n in enumerate(nets)])
def feeds(p, port):
    r = REACH[p[0]][0]
    (px, py), even = p[1], p[0] in ("big-electric-pole", "substation")
    x0, y0, x1, y1 = (px - r, py - r, px + r, py + r) if even else (px + .5 - r, py + .5 - r, px + .5 + r, py + .5 + r)
    return x0 < port[0] + 2 and x1 > port[0] - 2 and y0 < port[1] + 2 and y1 > port[1] - 2
SOURCE = [p for n, p, _ in things if n in ("solar-panel", "accumulator", "lightning-rod")]
def lit(link, ports):
    """Which of these ports come to have power, over these poles, each set by a port that has it already."""
    live = set(HOME) or {ports[0]}
    poles, grew = {p for p in link if any(near(q, p[1]) for q in live)}, True
    while grew:
        grew, grid = False, set()
        go = [p for p in poles if p in first]
        while go:
            c = go.pop()
            if c not in grid:
                grid.add(c); go += [q for q in link[c] if q in poles]
        for q in ports:
            if q not in live and any(feeds(p, q) for p in grid) and any(near(a, q) for a in live):
                live.add(q); poles |= {p for p in link if near(q, p[1])}; grew = True
    return live


near = lambda p, q: p[0] - 55 <= q[0] < p[0] + 55 and p[1] - 55 <= q[1] < p[1] + 55
first = {p for p in at if any(feeds(p, q) for q in HOME or ports[:1]) or any(max(abs(p[1][0] - q[0]), abs(p[1][1] - q[1])) <= REACH[p[0]][0] for q in SOURCE)}
ports = list(dict.fromkeys(ports))
live = lit(link, ports) if ports else set()
for n, f in enumerate(sys.argv[1:], 1) if ALL else ():         # and with no more than what is pasted by then
    if ports and any(born[q] == f for q in ports):
        by = set(sys.argv[1:n + 1])
        dark = [q for q in ports if born[q] in by and q not in lit({p: {q for q in l if tied[frozenset((p, q))] in by} for p, l in link.items() if at[p] in by}, [q for q in ports if born[q] in by])]
        print(f"   with {f}: no power yet at {dark}" if dark else "", end="\n" if dark else "")
print("ports that never get power:", sorted(set(ports) - live))
one, go = set(), [HOME[0] if HOME else ports[0]]
while go:
    c = go.pop()
    if c not in one:
        one.add(c); go += [q for q in ports if max(abs(q[0] - c[0]), abs(q[1] - c[1])) <= 50]
print("ports outside the first one's network:", sorted(set(ports) - one))
print("out of every port's reach:", sorted({(n, p) for n, p, _ in things if not any(near(a, p) for a in live)})[:12])
served = lambda p: any(q[0] - 25 <= p[0] < q[0] + 25 and q[1] - 25 <= p[1] < q[1] + 25 for q in live)
kit = lambda p: bool(HOME) and p[0] < 40 and p[1] < 40        # the starter stands in the network of the kit's own port
box = [(n, p) for n, p, _ in things if n.endswith(("requester-chest", "passive-provider-chest", "storage-chest")) or n in ("cargo-landing-pad", "rocket-silo")]
print("chests no port's robots serve:", sorted({(n, p) for n, p in box if not served(p) and not kit(p)}))
print("told by a network they are not in:", sorted({(f, n, p) for n, p, f in told if not served(p) and not kit(p)}))

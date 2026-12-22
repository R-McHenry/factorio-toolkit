"""python lab/reach.py: every Nauvis paste of spine.plan in the order of its lines, and what of it no roboport's robots reach when it is pasted
(ports by then: those pasted above it, less those taken out). Tracks that run side by side are read one after the other."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
ports, waiting = {(8, 8)}, []
WIRE, AREA = {"small-electric-pole": 7.5, "medium-electric-pole": 9, "big-electric-pole": 32, "substation": 18}, {"small-electric-pole": 2.5, "medium-electric-pole": 3.5, "big-electric-pole": 2, "substation": 9}
live, dark, later = {}, {}, set()       # the poles that have power, those pasted without: place -> name; the ports pasted and not yet up
at = lambda n, x, y: (x, y) if n in ("big-electric-pole", "substation") else (x + .5, y + .5)


def feed(ps):
    """the dark poles that the ports `ps` reach and a wire joins to a live one are live too"""
    todo = {p: n for p, n in dark.items() if seen(int(p[0] // 1), int(p[1] // 1), ps)}
    edge = list(live.items())
    if not live:
        live.update(todo); [dark.pop(q) for q in todo]; return
    while edge:
        (x, y), n = edge.pop()
        for q in [q for q, m in todo.items() if (q[0] - x) ** 2 + (q[1] - y) ** 2 <= min(WIRE[n], WIRE[m]) ** 2]:
            live[q] = todo.pop(q); dark.pop(q); edge.append((q, live[q]))


powered = lambda x, y: any(abs(px - x) <= AREA[n] + 2 and abs(py - y) <= AREA[n] + 2 for (px, py), n in live.items() if abs(px - x) < 12 and abs(py - y) < 12)
seen = lambda x, y, ps: any(px - 55 <= x < px + 55 and py - 55 <= y < py + 55 for px, py in ps)
for i, l in enumerate(open(os.path.join(HERE, "spine.plan"), encoding="utf8"), 1):
    l = l.split("#")[0].strip()
    m = re.search(r"\bdecon (-?\d+),(-?\d+),(-?\d+),(-?\d+)$", l)
    if m:
        x0, y0, x1, y1 = map(int, m.groups())
        gone = {(x, y) for x, y in ports if x0 - 1 <= x <= x1 + 2 and y0 - 1 <= y <= y1 + 2}
        ports -= gone
        if gone:
            print(f"{i}: out {sorted(gone)}")
    m = re.search(r"paste (out/([\w-]+)\.fkp) @(-?\d+),(-?\d+) ghosts$", l)
    if not m or m[2] in ("mines", "guns"):
        continue
    lay, dx, dy = read_layout(os.path.join(HERE, m[1])), int(m[3]), int(m[4])
    mine = [(e.name, lay.xy(e)[0] + dx, lay.xy(e)[1] + dy) for k, e in lay.entities.items() if not k.startswith("+stands")]
    more = {(x, y) for n, x, y in mine if n == "roboport"}
    dark.update({at(*e): e[0] for e in mine if e[0] in WIRE and at(*e) not in live})
    later |= more - ports
    linked = True
    while linked:                       # a port in the file counts once the ones before it reach it
        feed(ports)
        new = {p for p in later if seen(*p, ports) and powered(*p)}
        later -= new; more |= new
        linked = bool(new); ports |= new
    if more - ports:
        print(f"{i}: {m[2]}: its ports {sorted(more - ports)} are out of reach themselves, or no pole in reach brings them power")
    far = [(n, x, y) for n, x, y in mine if not seen(x, y, ports)]
    if new_ports := more & ports:
        done = [w for w in waiting if not [1 for n, x, y in w[2] if not seen(x, y, ports)]]
        for w in done:
            waiting.remove(w); print(f"{i}: {m[2]} brings {sorted(new_ports)}; now {w[1]} (line {w[0]}) can finish")
    if far:
        waiting.append((i, m[2], far))
        xs, ys = [x for _, x, _ in far], [y for _, _, y in far]
        print(f"{i}: {m[2]}: {len(far)} of {len(mine)} out of reach, {min(xs)},{min(ys)}..{max(xs)},{max(ys)}")
print("never in reach:", [(i, n, len([1 for _, x, y in far if not seen(x, y, ports)])) for i, n, far in waiting if [1 for _, x, y in far if not seen(x, y, ports)]])
print("ports at the end:", len(ports))

"""Guns that reach two hundred and twenty cells, after M11: with yellow packs the study is open (1,500 of seven kinds, twenty minutes for the labs). Five of them round the base shoot every nest in reach by themselves, and what does not live there does not come: the last forty hours need the robots elsewhere. Three benches by the robots' store (guns, radars, shells), tungsten plates by the freighter, a chest and a hand beside each gun."""
from make_front import *
SITES = {"nw": (104, -72), "n": (296, -156), "ne": (488, -100), "sw": (88, 165), "se": (396, 168)}
BENCH = [("ga", 200, "artillery-turret", "iron-gear-wheel=40 processing-unit=10 tungsten-plate=60 refined-concrete=60", 1, 2), ("gr", 203, "radar", "iron-plate=10 iron-gear-wheel=5 electronic-circuit=5", 8, 40), ("gs", 206, "artillery-shell", "explosives=8 calcite=1 tungsten-plate=4 radar=1", 8, 60)]
def bench():
    E, W = ["s0 medium-electric-pole 200,168"], []
    for t, x, item, goods, k, most in BENCH:
        E += [f"{t}m assembling-machine-2 {x},173 recipe={item}", f"{t}a fast-inserter {x - 1},171 N", f"{t}o inserter {x + 1},171 S {LIM(item, most)}", f"{t}r requester-chest {x - 1},170 {buffer([(g, int(n) * k) for g, n in (q.split('=') for q in goods.split())])}", f"{t}p passive-provider-chest {x + 1},170", f"{t}q medium-electric-pole {x},171"]
    fkp("art_bench", E, ["s0 gaq", "gaq grq", "grq gsq"])
def sites():
    from collections import Counter
    st = Stands("h17.json", "h18.json"); B = set(st.cells) | set(HARD); poles = {}
    for r in st.readings:
        for e in r.layout.entities.values():
            if e.name in ("medium-electric-pole", "big-electric-pole"): poles[tuple(r.layout.xy(e))] = e.name
    for f in sorted(os.listdir(OUT)):
        if f.endswith(".fkp") and f.startswith(("m10", "m11", "north_a", "front", "pocket", "arms_more", "farore", "shop")) :
            l = read_layout(os.path.join(OUT, f)); B |= cells(l)
            for e in l.entities.values():
                if e.name in ("medium-electric-pole", "big-electric-pole"): poles[tuple(l.xy(e))] = e.name
    for x, y in GUARD + MORE + [(a, b) for a, b, *_ in STANDS + HELD]: B |= rect(x - 1, y - 1, x + 8, y + 6)
    E, W, n = [], [], 0
    for t, (px, py) in SITES.items():
        best = None
        for x in range(px - 20, px + 20):
            for y in range(py - 20, py + 17):
                c = rect(x - 2, y - 2, x + 2, y + 3)
                if c & B: continue
                q = min(poles, key=lambda p: (p[0] - x - 1) ** 2 + (p[1] - y - 2) ** 2); d = ((q[0] - x - 1) ** 2 + (q[1] - y - 2) ** 2) ** .5
                if d <= 7.5 and (not best or abs(x - px) + abs(y - py) < best[0]): best = (abs(x - px) + abs(y - py), x, y, q)
        assert best, t; _, x, y, q = best; print(t, x, y, "pole", q)
        E += [f"{t}g artillery-turret {x},{y}", f"{t}i fast-inserter {x},{y + 2} S", f"{t}c requester-chest {x},{y + 3} {buffer([('artillery-shell', 10)])}", f"{t}q medium-electric-pole {x + 1},{y + 2}", f"{t}s {poles[q]} {q[0]},{q[1]}"]; W.append(f"{t}s {t}q"); B |= rect(x - 2, y - 2, x + 2, y + 3)
    fkp("art_sites", E, W)
FIRST = "  game --file ../spine/lua/first.lua military-3 military-4 artillery      # to the queue's front"
ART = ["[ # artillery (make_artillery.py): the study as soon as there are yellow packs, asked for again in case the queue pushed it out", "  when research utility-science-pack and made utility-science-pack >= 20", FIRST, "  game --file out/cargo_yard.lua hub=swallow trip=shells as=yards", "  paste out/art_bench.fkp @0,0 ghosts", "  at +30m", FIRST, "  at +1h", FIRST, "]",
       "[ when research artillery and made artillery-turret >= 1", "  as: paste out/art_sites.fkp @0,0 ghosts force", "  when built as", "  game --file out/cargo_yard.lua hub=swallow trip=0 as=yards", "  save guns", "]"]      # a part of M11, at its end: a stage of its own would move all that follows, and a play resumes only where nothing moved
if __name__ == "__main__": bench(); sites()

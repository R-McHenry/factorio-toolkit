"""Guns that reach two hundred and twenty cells, after M11: with yellow packs the study is open (1,500 of seven kinds, twenty minutes for the labs). Five of them round the base shoot every nest in reach by themselves, and what does not live there does not come: the last forty hours need the robots elsewhere. Three benches by the robots' store (guns, radars, shells), tungsten plates by the freighter, a chest and a hand beside each gun."""
import json
from make_front import *
SITES = {"nw": (78, -136), "n": (262, -240), "ne": (500, -140), "sw": (22, 182), "se": (396, 168)}      # out by the ring's stands, as far from any works as a pole allows: what the shells wake comes to the gun, and with one beside home's labs and one beside purple's circuits the play from the kit lost 300 turrets, 25 labs and four electromagnetic plants in twelve minutes (hour 44.3)
ORDER = ["n", "nw", "sw", "ne", "se"]      # one after the other: every nest in reach answers at once
BENCH = [("ga", 200, "artillery-turret", "iron-gear-wheel=40 processing-unit=10 tungsten-plate=60 refined-concrete=60", 1, 2), ("gr", 203, "radar", "iron-plate=10 iron-gear-wheel=5 electronic-circuit=5", 8, 40), ("gs", 206, "artillery-shell", "explosives=8 calcite=1 tungsten-plate=4 radar=1", 8, 60)]
def bench():
    E, W = ["s0 medium-electric-pole 200,168"], []
    for t, x, item, goods, k, most in BENCH:
        E += [f"{t}m assembling-machine-2 {x},173 recipe={item}", f"{t}a fast-inserter {x - 1},171 N", f"{t}o inserter {x + 1},171 S {LIM(item, most)}", f"{t}r requester-chest {x - 1},170 {buffer([(g, int(n) * k) for g, n in (q.split('=') for q in goods.split())])}", f"{t}p passive-provider-chest {x + 1},170", f"{t}q medium-electric-pole {x},171"]
    fkp("art_bench", E, ["s0 gaq", "gaq grq", "grq gsq"])
c_of = lambda x, y: rect(x - 2, y - 2, x + 2, y + 3)
def way(p, q, full):
    """Medium poles between P and Q, none nine cells from the next, on free ground; None where there is none."""
    out, at = [], p
    while ((q[0] - at[0]) ** 2 + (q[1] - at[1]) ** 2) ** .5 > 8.4:
        near = [(a, b) for a in range(at[0] - 8, at[0] + 9) for b in range(at[1] - 8, at[1] + 9) if (a - at[0]) ** 2 + (b - at[1]) ** 2 <= 70 and (a, b) not in full]
        if not near: return None
        nxt = min(near, key=lambda c: (c[0] - q[0]) ** 2 + (c[1] - q[1]) ** 2)
        if (nxt[0] - q[0]) ** 2 + (nxt[1] - q[1]) ** 2 >= (at[0] - q[0]) ** 2 + (at[1] - q[1]) ** 2 - 4: return None
        out.append(nxt); at = nxt
    return out
def sites():
    from collections import Counter
    st = Stands("h17.json", "h18.json"); B = set(st.cells) | set(HARD); poles = {}; ports = [tuple(r.layout.xy(e)) for r in st.readings for e in r.layout.entities.values() if e.name == "roboport"]
    for r in st.readings:
        for e in r.layout.entities.values():
            if e.name in ("medium-electric-pole", "big-electric-pole"): poles[tuple(r.layout.xy(e))] = e.name
    for f in sorted(os.listdir(OUT)):
        if f.endswith(".fkp") and f.startswith(("m10", "m11", "north_a", "front", "pocket", "arms_more", "farore", "shop")) :
            l = read_layout(os.path.join(OUT, f)); B |= cells(l)
            ports += [tuple(l.xy(e)) for e in l.entities.values() if e.name == "roboport"]
            for e in l.entities.values():
                if e.name in ("medium-electric-pole", "big-electric-pole"): poles[tuple(l.xy(e))] = e.name
    dull = ("gun-turret", "pole", "belt", "splitter", "wall", "pipe", "inserter"); works = {(int(c[0]), int(c[1])) for r in st.readings for e in r.layout.entities.values() if not any(d in e.name for d in dull) for c in [r.layout.xy(e)]}
    for f in sorted(os.listdir(OUT)):
        if f.endswith(".fkp") and f.startswith(("m10", "m11", "farore", "shop")): l = read_layout(os.path.join(OUT, f)); works |= {tuple(l.xy(e)) for e in l.entities.values() if not any(d in e.name for d in dull)}
    for x, y in GUARD + MORE + [(a, b) for a, b, *_ in STANDS + HELD]: B |= rect(x - 1, y - 1, x + 8, y + 6)
    for t, (px, py) in SITES.items():
        best = None
        for x in range(px - 24, px + 25):
            for y in range(py - 20, py + 21):
                c = rect(x - 2, y - 2, x + 2, y + 3)
                if c & B or min(max(abs(x - a), abs(y - b)) for a, b in ports) > 43: continue
                q = min(poles, key=lambda p: (p[0] - x - 1) ** 2 + (p[1] - y - 2) ** 2); d = ((q[0] - x - 1) ** 2 + (q[1] - y - 2) ** 2) ** .5
                if d > 40: continue
                far = min((((a - x) ** 2 + (b - y) ** 2) ** .5 for a, b in works), default=99); guns = [(gx, gy) for gx in (x - 11, x + 5) for gy in (y - 8, y + 1) if not rect(gx - 1, gy - 1, gx + 7, gy + 5) & (B | c)]
                if len(guns) >= 2 and (not best or min(far, 40) + 3 * min(len(guns), 3) - d / 4 > best[0]) and (chain := way(q, (x + 1, y + 2), B | c | set().union(*(rect(a - 1, b - 1, a + 7, b + 5) for a, b in guns[:3])))) is not None: best = (min(far, 40) + 3 * min(len(guns), 3) - d / 4, x, y, q, guns[:3], far, chain)
        assert best, t; _, x, y, q, guns, far, chain = best; print(t, x, y, "pole", q, "works", round(far), "stands", guns, "poles", chain)
        # a port beside it, for its shells and its stands' rounds: its cells x - 2 to x + 1, one of them in the last pole's reach
        full = B | c_of(x, y) | set(chain) | set().union(*(rect(a - 1, b - 1, a + 7, b + 5) for a, b in guns)); spots = [(a, b) for a in range(x - 7, x + 11) for b in range(y - 6, y + 12) if not rect(a - 2, b - 2, a + 1, b + 1) & full and min(abs(i - x - 1) for i in range(a - 2, a + 2)) <= 3 and min(abs(i - y - 2) for i in range(b - 2, b + 2)) <= 3]
        near = lambda p: min((max(abs(p[0] - a), abs(p[1] - b)) for a, b in ports), default=999); port = min(spots, key=near); print("   port", port, "next one", near(port)); assert near(port) <= 50, t; ports.append(port); B |= rect(port[0] - 2, port[1] - 2, port[0] + 1, port[1] + 1)
        fkp("art_" + t, [f"{t}g artillery-turret {x},{y}", f"{t}i fast-inserter {x},{y + 2} S", f"{t}c requester-chest {x},{y + 3} {buffer([('artillery-shell', 10)])}"], [])
        fkp(f"art_{t}_port", [f"{t}r roboport {port[0]},{port[1]}", f"{t}q medium-electric-pole {x + 1},{y + 2}", f"{t}s {poles[q]} {q[0]},{q[1]}"] + [f"{t}w{i} medium-electric-pole {a},{b}" for i, (a, b) in enumerate(chain)], [f"{u} {v}" for u, v in zip([f"{t}s"] + [f"{t}w{i}" for i in range(len(chain))], [f"{t}w{i}" for i in range(len(chain))] + [f"{t}q"])]); PLACED[t] = guns; B |= rect(x - 2, y - 2, x + 2, y + 3)
    json.dump(PLACED, open(os.path.join(HERE, "ents", "art_guns.json"), "w"))
PLACED = {}
_p = os.path.join(HERE, "ents", "art_guns.json"); GUNS = json.load(open(_p)) if os.path.exists(_p) else {}
FIRST = "  game --file ../spine/lua/first.lua military-3 military-4 artillery      # to the queue's front"
ART = ["[ # artillery (make_artillery.py): the study as soon as there are yellow packs, asked for again in case the queue pushed it out", "  when research utility-science-pack and made utility-science-pack >= 20", FIRST, "  game --file out/cargo_yard.lua hub=swallow trip=shells as=yards", "  paste out/art_bench.fkp @0,0 ghosts", "  at +30m", FIRST, "  at +1h", FIRST, "]",
       "[ when research artillery and made artillery-turret >= 1      # each gun behind stands of its own, that are full before it fires"] + [q for k, t in enumerate(ORDER) for q in (["  at +40m"] if k else []) + [f"  p_{t}: paste out/art_{t}_port.fkp @0,0 ghosts force", f"  when built p_{t}"] + [r for g, (x, y) in enumerate(GUNS.get(t, [])) for r in ("  when have gun-turret >= 60", f"  {t}{g}: paste out/guns12.fkp @{x},{y} ghosts force", "  at +2m", f"  game --file lua/arm.lua {x - 1},{y - 1},{x + 7},{y + 5} firearm-magazine=15 better=piercing-rounds-magazine")] + [f"  when " + " and ".join(f"built {t}{g}" for g in range(len(GUNS.get(t, [])))) + " and have artillery-turret >= 1", "  at +5m", f"  a_{t}: paste out/art_{t}.fkp @0,0 ghosts force", f"  when built a_{t}"]] + ["  save guns", "]"]      # (the shells' tungsten stays on the freighter's list: with it gone the guns fell silent after 71 shells, and three hours later the nests were back between the works and the north copper.)      # a part of M11, at its end: a stage of its own would move all that follows, and a play resumes only where nothing moved
if __name__ == "__main__": bench(); sites()

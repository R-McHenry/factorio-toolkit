"""Ram, the far ship. Writes ents/ram.ent, out/ram.fkp and out/ram_floor.lua. Bow is up (north); the hub stands on 0,0.

The gun deck, from the bow:  row F..F+4 railguns abreast | hands | belt A (railgun rounds left, uranium rounds right) | hands | guns | launchers | hands | belt B (rockets)
Belt A also runs down both sides to the flanks. Both belts start at the hub, split at the middle and END: they stand full, and every gun has a store beside it."""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from base import *
SHIP = os.path.dirname(os.path.abspath(__file__))
F, X0, X1 = -34, -30, 29                 # the bow's row, the sides
STERN = 31 if "--engine" in sys.argv else 27      # four rows more for the ring of the engine room
L, taken = [], {}
def put(line):
    name, at = line.split()[0 if ":" not in line.split()[0] else 1], line.split()[1 if ":" not in line.split()[0] else 2]
    if at in taken: sys.exit(f"ram: {line} on {taken[at]}")
    taken[at] = line; L.append(line)
def aim(*sizes): return " ignore-unprioritised=true priority-list='[" + ",".join(f'"{s}-{k}-asteroid"' for s in sizes for k in ("metallic", "carbonic", "oxide")) + "]'"
def only(item): return f" use_filters=true filters='[{{\"index\":1,\"name\":\"{item}\",\"quality\":\"normal\",\"comparator\":\"=\"}}]'"
MED = "--rails-medium" in sys.argv; GUNS = "--guns" in sys.argv; NAME = "ramb" if MED else (("rams" if "--spread" in sys.argv else "ramh") if "--bow" in sys.argv else "ramg") if GUNS else ("raml" if "--bow" in sys.argv else "ram")   # --guns: no launchers, belt B carries uranium rounds to two more rows of guns
RAIL, GUN, ROCKET = aim(*(("huge", "big", "medium") if MED else ("huge", "big"))), aim("small", "medium"), aim("medium")
def spread(lines):
    """--spread: neighbours prefer different targets, so that one volley is not spent on one asteroid. The kinds turn by one from gun to gun, and every other gun takes its second size first."""
    n, out = {}, []
    for l in lines:
        w = l.split(); kind = w[0]
        if kind in ("railgun-turret", "gun-turret"):
            i = n[kind] = n.get(kind, -1) + 1; sizes = ("huge", "big") if kind == "railgun-turret" else ("small", "medium"); kinds = ("metallic", "carbonic", "oxide")
            if i // 2 % 2 and "--kinds" not in sys.argv: sizes = sizes[::-1]      # --kinds: every railgun takes huge ones first, and only the kinds turn
            k = i // 2 % 3; l = l[:l.index(" ignore")] + " ignore-unprioritised=true priority-list='[" + ",".join(f'"{s}-{c}-asteroid"' for s in sizes for c in kinds[k:] + kinds[:k]) + "]'"
        out.append(l)
    return out
B = "fast-transport-belt"
mx = lambda x: -1 - x                    # the other side of the ship
A, C = F + 6, F + 14                     # the two belts' rows
SIDE_COL = 22                            # the column that takes belt A down to the flanks
# --- the bow
if NAME in ("ramh", "rams", "raml"):      # --bow: a gun between every two railguns, its top three rows behind theirs, clear of their fire at 36 degrees (lua/friendly.lua: a railgun kills what of ours stands in its line)
    for k in range(6):
        for c in (3 + 5 * k, mx(3 + 5 * k)): put(f"railgun-turret {c},{F + 2} N{RAIL}"); put(f"bulk-inserter {c},{F + 5} S")
        for g, h in ((1 + 5 * k, 5 * k), (mx(5 * k), mx(5 * k))): put(f"gun-turret {g},{F + 4}{GUN}"); put(f"inserter {h},{F + 5} S")
else:
  for k in range(20): x = X0 + 1 + 3 * k; put(f"railgun-turret {x},{F + 2} N{RAIL}"); put(f"bulk-inserter {x},{F + 5} S")
for x in range(0, X1 + 1):
    for side, d in ((x, "E"), (mx(x), "W")):
        if x == SIDE_COL - 1: continue
        put(f"{B} {side},{A} {d}")
s = "input_priority=none"
put(f"fast-splitter {SIDE_COL - 1},{A + 1} E"); put(f"fast-splitter {mx(SIDE_COL - 1)},{A} W")      # a splitter's anchor: N covers x-1 and x, E y-1 and y, S x and x+1, W y and y+1
for side in (SIDE_COL, mx(SIDE_COL)):
    for y in range(A + 1, C - 1): put(f"{B} {side},{y} S")
    put(f"fast-underground-belt {side},{C - 1} S ug=in"); put(f"fast-underground-belt {side},{C + 1} S ug=out")
    for y in range(C + 2, STERN - 6): put(f"{B} {side},{y} S")
guns = [x for x in range(2, 29, 2) if abs(x - SIDE_COL) > 2 or x == 24]      # two abreast of every hand; the side column keeps its lane
for x in guns:
    for g, h in ((x + 1, x), (mx(x), mx(x))): put(f"gun-turret {g},{A + 3}{GUN}"); put(f"inserter {h},{A + 1} N")
for x in range(6, 29, 2) if GUNS else ():
    if abs(x - SIDE_COL) <= 1: continue
    for g, h in ((x, x), (mx(x - 1), mx(x - 1))): put(f"gun-turret {g},{F + 12}{GUN}"); put(f"inserter {h},{C - 1} S"); put(f"gun-turret {g},{C + 3}{GUN}"); put(f"inserter {h},{C + 1} N")
for x in () if GUNS else (5, 8, 11, 14, 17, 26):                                   # launchers north of belt B ...
    for c in (x, mx(x)): put(f"rocket-turret {c},{F + 11}{ROCKET}"); put(f"inserter {c},{C - 1} S")
for x in () if GUNS else (7, 11, 15, 27):                                          # ... and south of it
    for c in (x, mx(x)): put(f"rocket-turret {c},{C + 3}{ROCKET}"); put(f"inserter {c},{C + 1} N")
# --- the flanks: railguns and guns by turns along the side column
for i, y in enumerate(range(C + 8, STERN - 8, 5)):
    for east in (True, False):
        col, hx = (SIDE_COL, SIDE_COL + 1) if east else (mx(SIDE_COL), mx(SIDE_COL + 1))
        pick = "W" if east else "E"
        if i % 2 == 0: put(f"railgun-turret {SIDE_COL + 4 if east else mx(SIDE_COL + 4)},{y} {'E' if east else 'W'}{RAIL}"); put(f"bulk-inserter {hx},{y} {pick}")
        else: put(f"gun-turret {SIDE_COL + 3 if east else mx(SIDE_COL + 2)},{y}{GUN}"); put(f"inserter {hx},{y} {pick}")
# --- from the hub: railgun rounds onto the left lane, uranium onto the right, rockets on a belt of their own
put("bulk-inserter -1,-5 S" + only("railgun-ammo")); put("bulk-inserter 1,-5 S" + only("uranium-rounds-magazine")); B2 = "uranium-rounds-magazine" if GUNS else "rocket"; put("bulk-inserter 3,-5 S" + only(B2))
for y in (-4, -3): put(f"bulk-inserter 4,{y} W" + only(B2))      # three hands for the rockets: one fell behind at 170 a minute
put(f"{B} -1,-6 N"); put(f"{B} -1,-7 E"); put(f"{B} 1,-6 N"); put(f"{B} 1,-7 W")
for y in range(-7, C + 1, -1): put(f"{B} 0,{y} N")
put(f"fast-underground-belt 0,{C + 1} N ug=in"); put(f"fast-underground-belt 0,{C - 1} N ug=out")
for y in range(C - 2, A + 2, -1): put(f"{B} 0,{y} N")
put(f"fast-splitter 0,{A + 2} N"); put(f"{B} 0,{A + 1} N"); put(f"{B} -1,{A + 1} N")
for y in range(-7, C + 2, -1): put(f"{B} 3,{y} N")
put(f"{B} 3,-6 N")
for y in range(-3, -6, -1): put(f"{B} 5,{y} N")
put(f"{B} 5,-6 W"); put(f"{B} 4,-6 W")
put(f"fast-splitter 3,{C + 2} N"); put(f"{B} 3,{C + 1} N"); put(f"{B} 2,{C + 1} N")
for x in range(3, X1 + 1):
    if x != SIDE_COL: pass
for x in range(3, X1 + 1): put(f"{B} {x},{C} E")
for x in range(2, X0 - 1, -1): put(f"{B} {x},{C} W")
# --- the hold: two rows of six bays a side... each touches the hub or another bay
for x in range(6, 21, 4):
    for y in (-2, 2, 6, 10):
        for c in (x, -x):
            if c > 0 and y == -2 and x == 6: continue      # the rockets' hands stand there
            put(f"cargo-bay {c},{y}")
# --- --walls: a big asteroid that passes the bow meets nothing until the hub; it loses to each thing it breaks what that thing had in health (350 a wall)
L_free = []
if "--walls" in sys.argv:
    NAME += ("e" if "--lean" in sys.argv else "") + "w" + ("k" if "--kinds" in sys.argv else "" if "--spread" in sys.argv else "n")
    for y in range(C + 6, -7):
        for x in range(-20, 20):
            if x not in (0, 3) and f"{x},{y}" not in taken: put(f"stone-wall {x},{y}")
    if NAME.startswith(("raml", "ramh", "rams")):      # and before each gun of the bow, no further forward than the railguns' own front, where their fire does not reach
        for k in range(6):
            for x in (5 * k, 5 * k + 1, mx(5 * k), mx(5 * k + 1)):
                for y in range(F, F + 3): put(f"stone-wall {x},{y}")
    for y in range(C + 6, STERN - 6):                    # the flanks: behind the front of the railguns there, whose fire goes outward
        for x in range(24, 29):
            for c in (x, mx(x)): L_free.append((c, y))
    for t in () if "--engine" in sys.argv else (-21, -7, 7, 21):                           # before the engines
        for y in range(STERN - 9, STERN - 4):
            for x in range(t - 3, t + 3): L_free.append((x, y))
    for y in range(-3, STERN - 6):                       # between the bays and the side belt
        for c in (21, mx(21)):
            if not ("--engine" in sys.argv and y > 13): L_free.append((c, y))      # the engine room's outer pipes
# --- the stern
for x in () if "--engine" in sys.argv else (-21, -7, 7, 21): put(f"thruster {x},{STERN - 1} N")      # --engine: they stand in ramx.fk with all that feeds them
def covered():
    d = set()
    for l in L:
        w = l.split(); n, (x, y) = w[0], map(int, w[1].split(",")); r = {"cargo-bay": (2, 1, 2, 1), "gun-turret": (1, 0, 1, 0), "rocket-turret": (1, 1, 1, 1), "thruster": (2, 2, 4, 4)}.get(n, (0, 0, 0, 0))
        if n == "railgun-turret": r = (1, 1, 2, 2) if w[2] in "NS" else (2, 2, 1, 1)
        if n == "fast-splitter": r = (1, 1, 1, 1)
        d |= {(a, b) for a in range(x - r[0], x + r[1] + 1) for b in range(y - r[2], y + r[3] + 1)}
    return d
if L_free:
    d = covered()
    for x, y in L_free:
        if (x, y) not in d and f"{x},{y}" not in taken: put(f"stone-wall {x},{y}")
if "--pierce" in sys.argv: L = [l.replace("uranium-rounds-magazine", "piercing-rounds-magazine") for l in L]      # they weigh a sixth, as plates and steel
if "--spread" in sys.argv: L = spread(L)
with open(os.path.join(SHIP, "ents", "ram.ent") if os.path.isdir(os.path.join(SHIP, "ents")) else (os.makedirs(os.path.join(SHIP, "ents")) or os.path.join(SHIP, "ents", "ram.ent")), "w") as f: f.write("# written by ram.py\n" + "\n".join(L) + "\n")
open(os.path.join(SHIP, "ram.fk"), "w").write(f'# Ram: see ram.py\nhull = Literal<file="ents/ram.ent"> @(0, 0)\n')
FLOOR = """-- Ram's floor, all of it at once. ARGS surface=platform-N
local s, t = game.surfaces[ARGS.kv.surface], {} for _, r in ipairs{%s} do for x = r[1], r[3] do for y = r[2], r[4] do if s.get_tile(x, y).name == "empty-space" then t[#t + 1] = {name = "space-platform-foundation", position = {x, y}} end end end end s.set_tiles(t) rcon.print(#t .. " floor")
"""
if __name__ == "__main__":
    force(research="all"); d = elaborate(os.path.join(SHIP, "ram.fk")); lay = standing_layout(d); c = cells(lay)
    seen = {}
    for k, e in lay.entities.items():
        for q in lay.cells(CAT, e):
            if q in seen: print("OVERLAP", e.name, q, seen[q])
            seen[tuple(q)] = e.name
    out = [q for q in c if not (X0 <= q[0] <= X1 and F <= q[1] <= STERN + 1)]; print("outside the hull:", sorted(out)[:6])
    write_layout(lay, os.path.join(SHIP, "out", NAME + ".fkp")); 
    rects = [(X0, F, X1, STERN + 1)]
    if "--lean" in sys.argv:      # floor only where something stands, and enough between to hold it together
        from collections import deque
        want = {tuple(q) for q in c} | {(x, y) for x in range(-4, 4) for y in range(-4, 4)}; hull = rect(X0, F, X1, STERN + 1)
        want &= hull; near = lambda q: [(q[0] + 1, q[1]), (q[0] - 1, q[1]), (q[0], q[1] + 1), (q[0], q[1] - 1)]
        while True:
            mass, dq = {(0, 0)}, deque([(0, 0)])
            while dq:
                for n in near(dq.popleft()):
                    if n in want and n not in mass: mass.add(n); dq.append(n)
            if mass >= want: break
            back, dq = {q: None for q in mass}, deque(mass)      # the shortest bridge from the mass to the nearest piece apart from it
            while dq:
                q = dq.popleft()
                if q in want and q not in mass: break
                for n in near(q):
                    if n in hull and n not in back: back[n] = q; dq.append(n)
            while q: want.add(q); q = back[q]
        rects = []
        for y in range(F, STERN + 2):
            x = X0
            while x <= X1:
                if (x, y) in want:
                    a = x
                    while (x + 1, y) in want: x += 1
                    rects.append((a, y, x, y))
                x += 1
        print("lean floor", len(want), "of", len(hull))
    open(os.path.join(SHIP, "out", NAME + "_floor.lua"), "w").write(FLOOR % ", ".join("{%d, %d, %d, %d}" % r for r in rects))
    # every belt gives to a belt, or ends where a hand takes from it
    at = {tuple(q): e for e in lay.entities.values() for q in lay.cells(CAT, e)}; V = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}; ends = []
    for e in lay.entities.values():
        if "belt" in e.name or "splitter" in e.name:
            if "underground" in e.name and dict(e.attrs).get("ug") == "in": continue
            d = lay.dir(e) or 0; v = V[d]
            for q in lay.cells(CAT, e):
                n = at.get((q[0] + v[0], q[1] + v[1]))
                if not n or not ("belt" in n.name or "splitter" in n.name): ends.append(tuple(q))
                elif (lay.dir(n) or 0) == (d + 8) % 16: ends.append((*q, "HEAD ON"))
                elif "splitter" in n.name and (lay.dir(n) or 0) != d: ends.append((*q, "INTO THE SIDE OF A SPLITTER"))
    print("belts end at", sorted(ends, key=str))
    from collections import Counter
    n = Counter(e.name for e in lay.entities.values()); print(dict(n), "floor", (X1 - X0 + 1) * (STERN + 2 - F), "slots", 59 + 20 * n["cargo-bay"]); print("bill", bill(lay))

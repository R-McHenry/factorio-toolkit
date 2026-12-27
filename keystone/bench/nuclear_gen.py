import os
# Writes the hand-placed pieces of the reactor block (blocks/ents/nuclear_seg.ent): python3.12 keystone/bench/nuclear_gen.py
# The layout is described in blocks/nuclear.fk. X0 is where the exchanger field starts.
E = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'blocks', 'ents', '')
W, H, X0 = 48, 93, 21
c, lines = {}, []
def put(x, y, text, w=1, h=1, key=None):
    """text stands at origin x,y; (w, h) is its footprint, checked for overlap."""
    ox = x - (w // 2 if w % 2 else w - 1); oy = y - (h // 2 if h % 2 else h - 1)
    for i in range(ox, ox + w):
        for j in range(oy, oy + h):
            assert (i, j) not in c, (i, j, text, c[(i, j)])
            assert 0 <= i < W and 0 <= j < H, (i, j, text)
            c[(i, j)] = text
    lines.append((key + ": " if key else "") + text)
def belt(x, y, d, key=None): put(x, y, f"fast-transport-belt {x},{y} {d}", key=key)
def ug(x, y, d, end): put(x, y, f"fast-underground-belt {x},{y} {d} ug={end}")
def pipe(x, y): put(x, y, f"pipe {x},{y}")
def heat(x, y): put(x, y, f"heat-pipe {x},{y}")
def pole(x, y, grid=""): put(x, y, f"medium-electric-pole {x},{y}{grid}")
def hand(key, x, y, d, long=False):
    put(x, y, f"{'long-handed' if long else 'fast'}-inserter {x},{y} {d}", key=key)

# -- cells: spent goes west on row 0, fuel east on row 2; a splitter takes this block's share of the fuel
for x in range(W): belt(x, 0, "W")
for x in range(W):
    if x != 1: belt(x, 2, "E")
put(1, 3, "fast-splitter 1,3 E", 1, 2, key="sp1")    # takes its own cluster first (ReactorSeg)
belt(2, 3, "S")
for y in range(4, 39): belt(2, y, "S")
c[(2, 39)] = c[(3, 39)] = "split"; lines.append("fast-splitter 2,39 S")
for y in range(40, 54): belt(2, y, "S")
belt(3, 40, "S"); belt(3, 41, "E")                                # the two fuel rows, north and south of the reactors
belt(2, 54, "E"); belt(3, 54, "E")
for y in (41, 54):
    ug(4, y, "E", "in"); ug(6, y, "E", "out")
    for i in range(7, 13): belt(i, y, "E", key=(("bn" if y == 41 else "bs") if i == 10 else None))   # ends at x 12, by the hands
# spent: two rows west into column 5, up, under the fuel row into the through row
for y in (40, 55):
    for i in range(6, 16): belt(i, y, "W")
belt(5, 55, "N")
for y in range(54, 3, -1): belt(5, y, "N")
ug(5, 3, "N", "in"); ug(5, 1, "N", "out")
# -- reactors (pieces of the module: only their ground here) and their hands
for x, y in ((9, 45), (14, 45), (9, 50), (14, 50)):
    for i in range(x - 2, x + 3):
        for j in range(y - 2, y + 3):
            assert (i, j) not in c; c[(i, j)] = "reactor"
# the two fuel hands of a belt stand side by side at its end (cells there at once), the used-cell hands outside them
hand("f1", 11, 42, "N"); hand("s1", 9, 42, "S", True); hand("f2", 12, 42, "N"); hand("s2", 14, 42, "S", True)
hand("f3", 11, 53, "S"); hand("s3", 9, 53, "N", True); hand("f4", 12, 53, "S"); hand("s4", 14, 53, "N", True)
put(6, 48, "decider-combinator 6,48 N", 1, 2, key="dec")
# -- the control island: the hands and the decider on their own grid, fed by a panel and an accumulator
put(9, 35, "solar-panel 9,35", 3, 3)
put(13, 35, "accumulator 13,35", 2, 2)
for p in ((11, 37), (10, 42), (13, 42), (6, 50), (10, 53), (13, 53)): pole(*p, grid=" power=island")
# -- heat: a trunk four wide east of the reactors, three rows three wide east of it
ROWS = (17, 46, 75)
for y in range(ROWS[0], ROWS[-1] + 3):
    for x in range(17, X0): heat(x, y)
for h in ROWS:
    for y in (h, h + 1, h + 2):
        for x in range(X0, X0 + 24): heat(x, y)
# -- eight exchangers either side of each row, their steam into a pipe row, fourteen turbines beyond it
for h in ROWS:
    for i in range(8):
        x = X0 + 1 + 3 * i
        put(x, h - 1, f"heat-exchanger {x},{h - 1}", 3, 2)
        for a in range(3):
            for b in (h + 3, h + 4): assert (x - 1 + a, b) not in c; c[(x - 1 + a, b)] = "exch"
        lines.append(f"heat-exchanger {x},{h + 3} S")
    for y in (h - 3, h + 5):
        for x in range(X0 + 1, X0 + 25): pipe(x, y)
    for t in range(7):
        x = X0 + 2 + 3 * t + t // 2
        for y in (h - 6, h + 8, h - 11, h + 13): put(x, y, f"steam-turbine {x},{y}", 3, 5)
    for y in (h - 1, h + 3):                                      # water from the column east of it
        for x in range(X0 + 24, W - 1): pipe(x, y)
# -- water: a row along the bottom, a column up the east side (a row clear below the turbines: their steam ends reach down)
for x in range(W): pipe(x, H - 1)
for y in range(ROWS[0] - 1, H - 1): pipe(W - 1, y)
# -- the grid that carries the power out
for h in ROWS:
    for k in range(4):
        for py in (h - 11, h - 6, h + 8, h + 13): pole(X0 + 7 * k, py)
    pole(X0 + 25, h + 1)
for p in ((0, 10), (8, 10), (14, 10)): pole(*p)

open(E + "nuclear_seg.ent", "w").write(
    "# one reactor cluster (48 x 93): 4 reactors, 48 exchangers, 84 turbines; spent row 0, fuel row 2, water row 92\n"
    + "\n".join(lines) + "\n")
n = {}
for l in lines:
    k = l.split(": ")[-1].split()[0]; n[k] = n.get(k, 0) + 1
print(n)

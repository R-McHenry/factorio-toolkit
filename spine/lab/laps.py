"""Does what a mall's loop is told to hold fit on it? python lab/laps.py [FILE.fk ...]
A hand drops on the far lane: hands outside the ring fill its inner lane, makers inside its outer one. A lane holds four items a tile; told to hold more than
three quarters of that it closes up, and whatever is short is the thing that finds no gap. A lap brings no more of an item than its limit: `a minute` is that ceiling."""
import os, re, sys
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RINGS = {"mall.fk": (46, 147, 86, 153), "mall2.fk": (46, 267, 84, 273), "mall3.fk": (46, 303, 84, 309)}
bad = 0
for f in sys.argv[1:] or RINGS:
    text = open(os.path.join(here, f), encoding="utf8").read()
    x, y, x1, y1 = RINGS[f]
    tiles = 2 * (x1 - x + y1 - y)
    lanes = {"inner": {}, "outer": {}}
    for m in re.finditer(r"^\w+ = (Onto\w*|Inner)<(?:item|recipe)=([\w-]+), limit=(\d+).*?@\((-?\d+), (-?\d+)", text, re.M):
        kind, item, n, a, b = m[1], m[2], int(m[3]), int(m[4]), int(m[5])
        lane = lanes["outer" if x < a < x1 and y < b < y1 else "inner"]
        lane[item] = max(lane.get(item, 0), n)
    for lane, what in lanes.items():
        s, room = sum(what.values()), tiles * 4
        over = s > room * .75
        bad += over
        print(f"   {f} {lane} lane: {s} of {room}{' TOO MUCH' if over else ''}; a minute:", *(f"{k} {n * 60 * 1.875 / tiles:.0f}" for k, n in sorted(what.items(), key=lambda q: -q[1])))
print(f"   {bad} lanes too full")

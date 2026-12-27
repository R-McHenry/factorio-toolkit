"""The spider's stations: every ghost of out/PART.fkp is given to the first station (in tour order) whose square
(half 20) holds it; out/stN.fkp holds them with their wires.  python3.12 st_gen.py"""
import os
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")
# (part, station x, y): in the order they are walked to
TOUR = [
    ("plantA", 390, -158), ("plantA", 366, -181), ("plantA", 372, -209), ("plantA", 344, -188), ("plantA", 318, -186),
    ("chain", 356, -168), ("chain", 388, -142), ("chain", 414, -122), ("chain", 440, -100), ("chain", 460, -76),
    ("coal", 396, -138), ("coal", 396, -106), ("coal", 396, -86), ("coal", 420, -86), ("coal", 432, -84),
    ("row", 446, -84), ("row", 470, -86), ("row", 500, -84), ("row", 455, -66),
    ("minea", 464, -92), ("minea", 500, -90), ("minea", 532, -87), ("minea", 560, -86),
    ("guard", 260, -199), ("guard", 290, -199), ("guard", 330, -199), ("guard", 362, -213),
    ("guard", 466, -103), ("guard", 500, -103), ("guard", 540, -103), ("guard", 582, -82), ("guard", 545, -33),
    ("plantB", 388, -152), ("plantB", 286, -186), ("plantB", 250, -186), ("plantB", 214, -186),
]
ENT, WIRES, PART = {}, [], {}
for p in ("plantA", "chain", "coal", "row", "minea", "guard", "plantB"):
    for line in open(os.path.join(OUT, p + ".fkp")):
        w = line.split()
        if w and w[0] == "e":
            if w[1] not in ENT:
                ENT[w[1]] = line.rstrip("\n"); PART[w[1]] = p
        elif w and w[0] == "w":
            WIRES.append((line.rstrip("\n"), w[3], w[4]))
# an entity written twice (a wire's far end) belongs to the first part that names it
def xy(k):
    x, y = ENT[k].split()[3].split(",")[:2]
    return float(x), float(y)
left = set(ENT); stations = []
for p, sx, sy in TOUR:
    got = sorted(k for k in left if PART[k] == p and max(abs(xy(k)[0] - sx), abs(xy(k)[1] - sy)) <= 20)
    left -= set(got); stations.append((p, sx, sy, got))
if left:
    print("LEFT", len(left), sorted((PART[k], xy(k)) for k in left)[:40])
at = {k: i for i, (_, _, _, got) in enumerate(stations) for k in got}
for i, (p, sx, sy, got) in enumerate(stations):
    wires = [(t, a, b) for t, a, b in set(WIRES) if a in at and b in at and max(at[a], at[b]) == i]
    keys = set(got) | {k for _, a, b in wires for k in (a, b)}
    # every wire between two poles of the file, old ones too: a paste cuts a standing wire between two of its poles that it lacks
    wires = [(t, a, b) for t, a, b in set(WIRES) if a in keys and b in keys]
    open(os.path.join(OUT, f"st{i}.fkp"), "w").write("\n".join([f"fkp 3 st{i}"] + [ENT[k] for k in sorted(keys)] + sorted(t for t, _, _ in wires)) + "\n")
    print(i, p, sx, sy, len(got))

# trees and rocks under the pieces, to be ordered out before a station's ghosts are pasted (a ghost on them is refused)
NATURE = [[] for _ in stations]
_left = [l.split() for l in open(os.path.join(OUT, "nature.txt"))]
for part, x, y in _left:
    for i, (p, sx, sy, got) in enumerate(stations):
        if p == part and max(abs(int(x) - sx), abs(int(y) - sy)) <= 21:
            NATURE[i].append((int(x), int(y))); break
    else:
        print("nature out of every station's reach", part, x, y)

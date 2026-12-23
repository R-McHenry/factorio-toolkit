"""The fence of mines round the standing base, and the west's roboports. A file a side, so that each goes up as soon as ports reach it:
guard_west (the first ports of the mall), guard_north (the far iron's), guard_east (the oil's and the robots'), guard_inner (the ribs' west and south, from their own ports), guard_copper (the far
copper's), guard_south (the south-east corner's, `corner.fk`), and guard, what is left, round the uranium and the reactors."""
from base import *
from make_lantern import ent
PORTS = [(40, 108), (5, 95), (-40, 95), (-36, 52), (-60, 5), (47, 28)]
# rows: from, to; a second one two cells further in stands between its mines (a mine wakes at 2.5 cells)
ROWS = [((-90, -26), (-90, 142)),                                 # west
        ((-88, -29), (92, -29)),                                  # north, under the lake
        ((-28, -42), (-8, -42)), ((-6, -42), (-6, -31)),          # round the plant's pump and its pipe: thirteen bites in it and the base stood dark for six minutes
        ((94, -33), (198, -33)), ((212, -100), (212, -36)),       # north, and up to the far iron's: three came in by that gap
        ((214, -104), (318, -104)), ((318, -100), (318, 0)),      # the far iron
        ((400, -179), (576, -179)), ((578, -177), (578, -74)),    # the far copper
        ((568, -72), (568, -30)), ((468, -28), (566, -28)),       # the big iron south of it
        ((-88, 146), (-12, 146)), ((-10, 148), (-10, 248)), ((-8, 250), (34, 250)), ((37, 252), (37, 290)),      # the ribs' west and south, from the
        ((36, 294), (222, 294)), ((236, 232), (236, 268)),        # ports that stand with them; the silo's port reaches further
        ((412, 32), (496, 32)), ((412, 136), (500, 136)),         # the uranium and the reactors, the lake on their east
        ((26, 298), (26, 334)), ((28, 336), (270, 336)), ((270, 236), (270, 332)), ((236, 150), (236, 230))]
stand = Stands([n for n in order() if n not in ("guard", "lantern", "swallow")])
FAR = read_terrain(os.path.join(HERE, "ground-copper.txt"))        # x 150..580, y -180..45
bad = stand.cells | HARD | SOFT | frozenset(FAR.blocking()) | frozenset(FAR.cliffs)
near = lambda x, y: any(px - 55 <= x < px + 55 and py - 55 <= y < py + 55 for px, py in list(stand.ports) + PORTS)
mines = []
for (x0, y0), (x1, y1) in ROWS:
    n, along = max(x1 - x0, y1 - y0), x1 > x0
    inward = 2 if (y0 < 200 if along else x0 < 200) else -2
    for i in range(0, n + 1, 2):
        x, y = (x0 + i, y0 + inward * (i // 2 % 2)) if along else (x0 + inward * (i // 2 % 2), y0 + i)
        if near(x, y) and (x, y) not in bad and (x, y) not in {(a, b) for px, py in PORTS for a in range(px - 2, px + 2) for b in range(py - 2, py + 2)}:
            mines.append((x, y))
ent("guard", [f"roboport {x},{y}" for x, y in PORTS] + [f"land-mine {x},{y}" for x, y in mines])
print(len(mines), "mines")
if __name__ == "__main__":
    d, lay = district("guard", box=(-100, -190, 590, 340), joins=(-60, -10, 105, 130), loose=["fe4", "circuits_more"], later={
        "guard_west": (-100, -45, 93, 143), "guard_copper": (380, -190, 590, 0), "guard_north": (94, -110, 330, 10),
        "guard_east": (230, 140, 240, 231), "guard_inner": (-100, 144, 240, 297), "guard_south": (0, 233, 280, 340)})

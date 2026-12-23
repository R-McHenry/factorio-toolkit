"""The southern copper field (copper4.fk): its ports with their poles, lasers and mines first, for they show the ground, then drills and lines, last the two joins."""
from base import *
from lines import *
from make_copper2 import trail
from make_lantern import ent

FAR = read_terrain(os.path.join(HERE, "ground-south.txt"))        # x 90..350, y 20..690
BAD = HARD | frozenset(FAR.blocking()) | frozenset(FAR.cliffs)
PORTS = ports_of("copper4")
BOX = (224, 20, 316, 668)
FIELD = rect(256, 627, 301, 659)
FROM = (254, 640)
stand = Stands(order()[:order().index("copper4")])
SOUTH = rect(236, 345, 316, 668)                          # its own ground: a picket that stands there goes
TAKEN = {c for f in glob.glob(os.path.join(OUT, "pickets[0-9].fkp")) for c in cells(read_layout(f))} | stand.cells
STANDING = [(285, 62), (240, 86), (222, 133), (184, 175), (219, 222), (219, 284)]        # whose builders reach the lines' upper half


def edit(d, lay):
    d, lay = worked_out(ground=FAR)(d, lay)
    line = trail([FROM] + PORTS[::-1] + [(223, 284)])
    return d, stood(lay, poles(line, BAD | FIELD | TAKEN | cells(lay), ports=PORTS))


near = lambda x, y: any(px - 55 <= x < px + 55 and py - 55 <= y < py + 55 for px, py in PORTS)
ring = [(248 + i, 620 + i // 2 % 2 * 2) for i in range(0, 58, 2)] + [(248 + i, 666 - i // 2 % 2 * 2) for i in range(0, 58, 2)] \
    + [(304 - i // 2 % 2 * 2, 622 + i) for i in range(0, 44, 2)] + [(244 + i // 2 % 2 * 2, 620 + i) for i in range(0, 46, 2)]
GAPS = rect(248, 612, 266, 626)            # where the lines go out
turrets = []
for px, py in PORTS:
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        cx, cy = px + 7 * sx, py + 7 * sy
        free = [(max(abs(x - cx), abs(y - cy)), x, y) for x in range(cx - 4, cx + 5) for y in range(cy - 4, cy + 5)
                if not rect(x - 2, y - 2, x + 1, y + 1) & (BAD | FIELD | rect(255, 260, 273, 668) | TAKEN - SOUTH)]
        if free:
            turrets.append(min(free)[1:])
held = {c for x, y in turrets for c in rect(x - 1, y - 1, x, y)} | {c for x, y in PORTS for c in rect(x - 4, y - 4, x + 4, y + 4)}
ent("copper4_guard", [f"land-mine {x},{y}" for x, y in ring if (x, y) not in BAD | GAPS | FIELD | held and near(x, y)] + [f"laser-turret {x},{y}" for x, y in turrets])
if __name__ == "__main__":
    d, lay = district("copper4", box=BOX, edit=edit, options=dict(work=4_000_000), over={(280, 35), (309, 28)}, later={"copper4_join": ["j1/", "j2/"]},
                      keep=BAD | TAKEN - SOUTH | beyond(BOX, PORTS + STANDING), joins=(205, 270, 235, 300))
    part("copper4_ports", d, lay, [f"p{i}" for i in range(1, 9)] + ["guard"], nets=[])
    ports = read_layout(os.path.join(OUT, "copper4_ports.fkp"))      # no eye has been south of row 640 until the seventh port stands, and a paste into ground never seen is refused whole
    write_layout(split(ports, (200, 280, 330, 612), os.path.join(OUT, "copper4_ports.fkp")), os.path.join(OUT, "copper4_south.fkp"))

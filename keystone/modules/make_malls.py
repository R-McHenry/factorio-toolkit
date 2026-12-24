"""Writes modules/mall.fk: a mall is a table. ring(NAME, inside, north, south) makes one module; a new product is one more pair (recipe, limit).
A mall is 44 wide and 19 high round a mixed ring (0,0)..(40,6). Ports on its east side: iron row 0, brick row 2, copper row 3, steel row 5.
Stone and wood come by robot. `inside` makes parts for the ring, up to 11; `north` and `south` make goods for the robots, up to 13 and 11."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import line
M = os.path.dirname(os.path.abspath(__file__))
def ring(name, inside, north, south):
    assert len(inside) <= 13 and len(north) <= 13 and len(south) <= 11, "a side of the ring is full"
    r = [l for l in line((0, 0), (40, 0), (40, 6), (0, 6), (0, 0))[:-1] if not l.startswith("transport-belt 40,3 ")]
    r += line((1, -6), (40, -6)) + line((1, 12), (40, 12)) + ["inserter 41,-6 W", "storage-chest 42,-6", "inserter 41,12 W", "storage-chest 42,12"]
    r += line((43, 0), (42, 0), (42, 1))[:-1] + line((43, 2), (42, 2)) + line((43, 3), (42, 3), (42, 4))[:-1] + line((43, 5), (42, 5)) + ["transport-belt 42,1 W", "transport-belt 42,4 W"]      # the two ends turn to their hands: facing south they dripped iron onto the brick and copper onto the steel, and the brick stood still for good
    open(os.path.join(M, "ents", name.lower() + ".ent"), "w").write("# written by make_malls.py\n" + "\n".join(r) + "\n")
    s, g = [f'  belts = Literal<file="ents/{name.lower()}.ent"> @(0, 0)', "  read = Reader @(40, 3)"], []
    on = [("iron-plate", 100, 41, 0, 1), ("iron-plate", 100, 41, 1, 1), ("stone-brick", 30, 41, 2, 1), ("copper-plate", 60, 41, 3, 1), ("copper-plate", 60, 41, 4, 1), ("steel-plate", 40, 41, 5, 1), ("stone", 30, 38, 7, 2), ("wood", 10, 36, 7, 2)]
    for i, (item, lim, x, y, rot) in enumerate(on): s.append(f"  on{i} = Board<item={item}, limit={lim}{', hand=fast-inserter' if item == 'iron-plate' else ''}> @({x}, {y}, rot {rot})"); g.append(f"on{i}.gate")
    s += ["  stone = Ask<item=stone, count=50> @(38, 8)", "  wood = Ask<item=wood, count=20> @(36, 8)"]
    for i, (q, lim) in enumerate(inside): s.append(f"  in{i} = Inside<recipe={q}, limit={lim}> @({2 + 3 * i}, 0)"); g.append(f"in{i}.gate")
    for i, (q, lim) in enumerate(north): s.append(f"  n{i} = Outside<recipe={q}, limit={lim}> @({2 + 3 * i}, -1)")
    for i, (q, lim) in enumerate(south): s.append(f"  s{i} = Outside<recipe={q}, limit={lim}> @({2 + 3 * i}, 7, rot 2)")
    s += ["  port iron: in iron-plate @(43, 0, e) rate=2.5/s", "  port brick: in stone-brick @(43, 2, e) rate=0.25/s", "  port copper: in copper-plate @(43, 3, e) rate=1.66/s", "  port steel: in steel-plate @(43, 5, e) rate=0.5/s", "  wire counts red: read.count -> " + ", ".join(g)]
    return f"module {name} box (0, -6) (43, 12) {{\n" + "\n".join(s) + "\n}\n"
FIRST = ring("FirstMall",
    [("iron-gear-wheel", 60), ("copper-cable", 60), ("electronic-circuit", 40), ("copper-cable", 60), ("iron-gear-wheel", 60), ("copper-cable", 60),
     ("electronic-circuit", 40), ("inserter", 12), ("transport-belt", 16), ("pipe", 20), ("assembling-machine-1", 4), ("iron-stick", 30)],
    [("transport-belt", 400), ("inserter", 150), ("assembling-machine-1", 20), ("electric-mining-drill", 20), ("stone-furnace", 40),
     ("long-handed-inserter", 40), ("pipe", 200), ("small-electric-pole", 60), ("lab", 12),
     ("medium-electric-pole", 100), ("big-electric-pole", 20), ("assembling-machine-2", 20), ("pipe-to-ground", 40)],
    [("underground-belt", 50), ("splitter", 30), ("transport-belt", 400), ("inserter", 150),
     ("fast-inserter", 40), ("steel-furnace", 40), ("storage-tank", 5), ("pumpjack", 4), ("chemical-plant", 10), ("oil-refinery", 2), ("radar", 3)])        # belts and hands twice: everything is made of them
open(os.path.join(M, "mall.fk"), "w").write('# written by make_malls.py, which holds the tables\nimport Reader, Board, Inside, Outside, Ask from "loop.fk"\n' + FIRST)

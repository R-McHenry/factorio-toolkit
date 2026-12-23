"""F3, the mall on the bus head: one table of what it makes. A new product is one more line."""
from base import *
X0, X1, T, B = 50, 90, 110, 116                       # the ring's corners, clockwise
SLOT = lambda i: 52 + 3 * i
INSIDE = [("iron-gear-wheel", 60), ("copper-cable", 60), ("electronic-circuit", 40), ("copper-cable", 60), ("iron-gear-wheel", 60), ("copper-cable", 60),
          ("electronic-circuit", 40), ("inserter", 12), ("transport-belt", 16), ("pipe", 20), ("assembling-machine-1", 4)]
NORTH = [("transport-belt", 400), ("inserter", 150), ("assembling-machine-1", 20), ("electric-mining-drill", 20), ("stone-furnace", 40),
         ("long-handed-inserter", 40), ("pipe", 200), ("small-electric-pole", 60), ("lab", 6)]
SOUTH = [("underground-belt", 50), ("splitter", 30), ("transport-belt", 400), ("inserter", 150)]     # belts and hands twice: everything is made of them
READ = (X1, 113)
ring = line((X0, T), (X1, T), (X1, B), (X0, B), (X0, T))[:-1]
ent("mall_belts", [l for l in ring if not l.startswith(f"transport-belt {READ[0]},{READ[1]} ")]
    + line((X0 + 1, T - 6), (X1, T - 6)) + line((X0 + 1, B + 6), (X1, B + 6))
    + [f"inserter {X1 + 1},{T - 6} W", f"storage-chest {X1 + 2},{T - 6}", f"inserter {X1 + 1},{B + 6} W", f"storage-chest {X1 + 2},{B + 6}"])
ent("mall_feeds", line((100, 97), (100, 107), (92, 107), (92, 112)) + line((106, 95), (106, 118), (105, 118))
    + ["underground-belt 104,118 W ug=in", "underground-belt 99,118 W ug=out"] + line((98, 118), (92, 118), (92, 114)))
src, gates = ['import Reader, Board, Inside, Outside, Ask from "loop.fk"', 'belts = Literal<file="ents/mall_belts.ent"> @(0, 0)', 'feeds = Literal<file="ents/mall_feeds.ent"> @(0, 0)',
              f"read = Reader @({READ[0]}, {READ[1]})"], []
for n, (item, lim, x, y, rot) in enumerate([("iron-plate", 100, 91, 110, 1), ("iron-plate", 100, 91, 111, 1), ("iron-plate", 100, 91, 112, 1), ("copper-plate", 60, 91, 114, 1), ("copper-plate", 60, 91, 115, 1),
                                            ("stone", 30, 88, 117, 2), ("wood", 10, 86, 117, 2)]):
    src.append(f"on{n} = Board<item={item}, limit={lim}> @({x}, {y}, rot {rot})"); gates.append(f"on{n}.gate")
src += ["stone = Ask<item=stone, count=50> @(88, 118)", "wood = Ask<item=wood, count=20> @(86, 118)"]
for i, (r, lim) in enumerate(INSIDE): src.append(f"in{i} = Inside<recipe={r}, limit={lim}> @({SLOT(i)}, {T})"); gates.append(f"in{i}.gate")
for i, (r, lim) in enumerate(NORTH): src.append(f"n{i} = Outside<recipe={r}, limit={lim}> @({SLOT(i)}, {T - 1})")
for i, (r, lim) in enumerate(SOUTH): src.append(f"s{i} = Outside<recipe={r}, limit={lim}> @({SLOT(i)}, {B + 1}, rot 2)")
src.append("wire counts red: read.count -> " + ", ".join(gates))
open(os.path.join(HERE, "mall.fk"), "w").write("# written by make_mall.py\n" + "\n".join(src) + "\n")
if __name__ == "__main__":
    district("mall", box=(48, 95, 108, 124), stands=Stands("f2.json"), research="all", parts={"mall": []})

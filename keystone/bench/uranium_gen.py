import os
# Writes the hand-placed pieces of the uranium supply (blocks/ents/uranium_*.ent): python3.12 keystone/bench/uranium_gen.py
E = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'blocks', 'ents', '')
def write(name, head, lines):
    open(E + name + ".ent", "w").write("# " + head + "\n" + "\n".join(lines) + "\n")
def belt(x, y, d): return f"fast-transport-belt {x},{y} {d}"
def hand(x, y, d, key=None, long=False): return (key + ": " if key else "") + f"{'long-handed' if long else 'fast'}-inserter {x},{y} {d}"
def pole(x, y): return f"medium-electric-pole {x},{y}"
# -- the mine: one segment of 7 x 7, four drills about a belt that runs east, acid through them on rows 1 and 5
L = [belt(x, 3, "E") for x in range(7)] + [pole(6, 2), "pipe 6,1", "pipe 6,5"]
for x in (1, 4):
    L.append(f"electric-mining-drill {x},1 S resource=uranium-ore"); L.append(f"electric-mining-drill {x},5 resource=uranium-ore")
write("uranium_mine_seg", "four electric drills about a belt (row 3, east), acid passing through them on rows 1 and 5", L)
write("uranium_mine_head", "the acid's way onto rows 1 and 5 (one column), under the belt row",
      ["pipe 0,1", "pipe-to-ground 0,2 N", "pipe-to-ground 0,4 S", "pipe 0,5", pole(0, 3)])
# -- the plant (40 x 21): ore east along row 0 into four centrifuges, products along row 6, a filter splitter, the cell maker
L = [belt(x, 0, "E") for x in range(0, 16)]
for k, cx in enumerate((3, 7, 11, 15)):
    L.append(hand(cx, 1, "N", f"h{k + 1}"))
    L.append(f"centrifuge {cx},3 recipe=uranium-processing")
    L.append(hand(cx, 5, "N"))
L += [pole(x, y) for y in (1, 5) for x in (1, 5, 9, 13, 17)]
L += [belt(x, 6, "E") for x in range(3, 19)]
L.append("sp: fast-splitter 19,7 E")                                    # U-235 out to the right (row 7), U-238 on along row 6
L += [belt(x, 6, "E") for x in range(20, 31)]                           # U-238, past the maker, to the store's first hand
L += [belt(20, 7, "E"), belt(21, 7, "S"), belt(21, 8, "S"), belt(21, 9, "S"), belt(21, 10, "S")]
L += [hand(22, 10, "W"), "chest: steel-chest 23,10", hand(24, 10, "W")]   # the U-235 store feeds the maker
L += ["a: assembling-machine-2 26,10 recipe=uranium-fuel-cell", hand(26, 8, "N", long=True)]
L += [belt(x, 14, "E") for x in range(0, 0)]
L += [belt(x, 13, "E") for x in range(0, 27)]                           # iron from the west
L += [hand(26, 12, "S")]
L += [hand(28, 10, "W", "hc")] + [belt(x, 10, "E") for x in range(29, 40)]    # the cells, out east
L += [belt(x, 14, "W") for x in range(33, 40)]                          # spent cells in from the east
L += [hand(33, 15, "N", "hr"), "steel-chest 33,16", hand(33, 17, "N"), "steel-chest 33,18", hand(33, 19, "N"), "steel-chest 33,20"]
L += [pole(x, y) for x, y in ((20, 4), (24, 8), (29, 8), (25, 12), (29, 12), (31, 16), (31, 20))]
# the count of the cells under way (uranium.fk): two that turn the hands' pulses into signal-C, one that sums them
L += ["co: arithmetic-combinator 30,9 N", "cr: arithmetic-combinator 31,9 N", "acc: arithmetic-combinator 32,9 N"]
write("uranium_plant", "ore in row 0 west, iron in row 13 west, cells out row 10 east, spent cells in row 14 east", L)
# -- the U-238 store: ten steel chests in a column (2 x 20), each hand lifting from the chest below into the next
L = []
for i in range(10):
    y = 19 - 2 * i
    L.append(hand(0, y, "S")); L.append(f"steel-chest 0,{y - 1}")
L += [pole(1, y) for y in (2, 7, 12, 17)]
write("uranium_store", "ten steel chests in a column, filled from the belt or chest below it; put another above for ten more", L)

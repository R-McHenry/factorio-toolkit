"""Writes the drawings of the science block: python3.12 keystone/bench/science_gen.py
   -> keystone/blocks/ents/science_{red,green,blue,west}.ent and keystone/blocks/science.fk"""
import os
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class Ent:
    def __init__(s): s.lines, s.at = [], {}
    def put(s, name, x, y, d="", extra=""):
        assert (x, y) not in s.at, (name, x, y, s.at.get((x, y)))
        s.at[x, y] = name
        s.lines.append(" ".join(v for v in (name, f"{x},{y}", d, extra) if v))
    def run(s, y, x0, x1, d):
        for x in range(x0, x1 + 1): s.put("$belt", x, y, d)
    def col(s, x, y0, y1, d):
        for y in range(y0, y1 + 1): s.put("$belt", x, y, d)
    def ug(s, x0, x1, y, d):  # entrance at x0, exit at x1
        s.put("$under", x0, y, d, "ug=in"); s.put("$under", x1, y, d, "ug=out")
    def hand(s, x, y, d, long=False): s.put("long-handed-inserter" if long else "$hand", x, y, d)
    def poles(s, y, xs):
        for x in xs: s.put("$pole", x, y)
    def split(s, x, y):  # facing east, covers y-1 and y
        assert (x, y - 1) not in s.at; s.at[x, y - 1] = "$split"; s.put("$split", x, y, "E")
    def save(s, name, head):
        open(os.path.join(K, "blocks", "ents", name), "w").write(head + "\n".join(s.lines) + "\n")

# Red: 1 gear maker, 4 pack makers. Rows: 0 copper, 1 packs out (west), 2 hands, 3-5 makers, 6 hands, 7 gears, 8 iron.
r = Ent()
r.run(0, 0, 14, "E"); r.run(1, 0, 14, "W"); r.run(7, 1, 13, "E"); r.run(8, 0, 14, "E")
r.hand(0, 6, "S", long=True); r.hand(1, 6, "N"); r.hand(2, 6, "S", long=True)
for c in (4, 7, 10, 13):
    r.hand(c - 1, 2, "N", long=True); r.hand(c, 2, "S"); r.hand(c, 6, "S")
r.poles(2, (1, 8, 14)); r.poles(6, (3, 5, 11))
r.save("science_red.ent", "# red science, one segment, 15 x 9\n")

# Green: inserter maker, gear maker handing to both its neighbours, belt maker, 4 pack makers.
# Rows: 0 green circuits, 1 circuits split off (cols 1-2) then belts (cols 10-22), 2 packs out (west), 3 hands, 4-6 makers,
# 7 hands, 8 inserters, 9 iron.
g = Ent()
g.split(0, 1); g.run(0, 1, 23, "E"); g.run(1, 1, 2, "E"); g.run(1, 10, 22, "E"); g.run(2, 0, 23, "W")
g.run(8, 2, 22, "E"); g.run(9, 0, 23, "E")
g.hand(2, 3, "N", long=True); g.hand(10, 3, "S", long=True)
g.hand(4, 5, "E"); g.hand(8, 5, "W")
g.hand(1, 7, "S", long=True); g.hand(2, 7, "N"); g.hand(5, 7, "S", long=True); g.hand(7, 7, "S", long=True); g.hand(10, 7, "S", long=True)
for c in (13, 16, 19, 22):
    g.hand(c - 1, 3, "N", long=True); g.hand(c, 3, "S"); g.hand(c, 7, "S")
g.poles(3, (4, 8, 14, 20)); g.poles(7, (3, 9, 15, 21))
g.save("science_green.ent", "# green science, one segment, 24 x 10\n")

# Blue: 7 engine makers, a gear and a pipe maker, 8 pack makers.
# Rows: 0 steel, 1 gears and pipes (west), 2 hands, 3-5 engines, gear, pipe, 6 hands, 7 iron, 8 sulfur (north lane) with
# engines (south lane), 9 hands, 10-12 pack makers, 13 hands, 14 packs out (west), 15 red circuits.
# The pipe maker's belt turns back on itself so that pipes ride the south lane and the gears, dropped later, the north.
b = Ent()
b.run(0, 0, 22, "E"); b.ug(23, 27, 0, "E")
b.put("$belt", 25, 1, "E"); b.put("$belt", 26, 1, "N"); b.put("$belt", 26, 0, "W"); b.put("$belt", 25, 0, "W")
b.put("$belt", 24, 0, "S"); b.run(1, 1, 24, "W")
b.run(7, 0, 27, "E"); b.run(8, 0, 27, "E"); b.run(14, 0, 27, "W"); b.run(15, 0, 27, "E")
for i in range(7):
    b.hand(3 * i, 2, "N", long=True); b.hand(3 * i + 1, 2, "N"); b.hand(3 * i + 1, 6, "N", long=True)
b.hand(22, 2, "S"); b.hand(25, 2, "S"); b.hand(22, 6, "S"); b.hand(25, 6, "S")
for c in range(4, 26, 3):
    b.hand(c, 9, "N"); b.hand(c, 13, "N"); b.hand(c - 1, 13, "S", long=True)
b.poles(2, (2, 8, 14, 20, 26)); b.poles(6, (2, 8, 14, 20, 26)); b.poles(13, (5, 11, 17, 23))
b.save("science_blue.ent", "# blue science, one segment, 28 x 16\n")

# The west end, 7 columns: the iron belt split to the three kinds, the green packs joining the red packs' belt, sulfur onto
# one lane. Red at row 0, green at row 9, blue at row 20.
w = Ent()
w.run(0, 0, 6, "E"); w.run(1, 0, 6, "W")
w.col(1, 2, 10, "N"); w.put("$belt", 1, 11, "N"); w.ug(4, 2, 11, "W"); w.run(11, 5, 6, "W")
w.ug(0, 4, 9, "E"); w.run(9, 5, 6, "E")
w.run(18, 0, 1, "E"); w.split(2, 18); w.col(3, 9, 17, "N"); w.run(8, 3, 6, "E")
w.put("$belt", 3, 18, "E"); w.split(4, 19); w.run(18, 5, 6, "E"); w.col(5, 19, 26, "S"); w.run(27, 5, 6, "E")
w.run(20, 0, 3, "E"); w.ug(4, 6, 20, "E")
w.put("$belt", 0, 27, "E"); w.put("$belt", 1, 27, "S"); w.run(28, 0, 6, "E")
w.run(34, 0, 6, "W"); w.run(35, 0, 6, "E")
w.save("science_west.ent", "# the west end of the science block, 7 x 36\n")

def asm(name, recipe, x, y): return f"  {name} = Assembler<entity=$m, recipe={recipe}> @({x}, {y})"
def lst(names, end): return ", ".join(f"{n}.{end}" for n in names)

fk = ['''# Red, green and blue science from the shared supplies. A segment makes 36 red, 30 green and 30 blue packs a minute on assembling-machine-2;
# the three kinds are rows of their own, each growing east by segments, with nothing standing moved. Gears, belts, inserters,
# pipes and engines are made in the segment that uses them. One fast belt of iron carries five segments of all three. A segment takes a second:
#   red    15 x 9    1.2 iron, 0.6 copper
#   green  24 x 10   2.25 iron, 0.5 green circuits
#   blue   28 x 16   2 iron, 0.53 steel, 0.75 red circuits, 0.25 sulfur
#   in, west:  copper row 0, green circuits row 9, iron row 18, steel row 20, sulfur row 27, red circuits row 35
#   out, west: row 1 (red packs on the north lane, green on the south), row 34 (blue packs)
# Drawn by bench/science_gen.py, which writes this file and the four .ent files.
import Assembler from "machines.fk"

module RedSeg<m = assembling-machine-2, hand = fast-inserter, belt = fast-transport-belt, pole = medium-electric-pole> box (0, 0) (14, 8) {
  d = Literal<file="ents/science_red.ent", hand=$hand, belt=$belt, pole=$pole> @(0, 0)''']
p = ["p1", "p2", "p3", "p4"]
fk.append(asm("g", "iron-gear-wheel", 1, 4))
fk += [asm(n, "automation-science-pack", 4 + 3 * i, 4) for i, n in enumerate(p)]
fk.append(f'''  port cu_i: in copper-plate @(0, 0, w)
  port cu_o: out copper-plate @(14, 0, e)
  port fe_i: in iron-plate @(0, 8, w)
  port fe_o: out iron-plate @(14, 8, e)
  port s_i: in automation-science-pack @(14, 1, eR)
  port s_o: out automation-science-pack @(0, 1, wR)
  net cu: cu_i -> cu_o, {lst(p, "feed")}
  net fe: fe_i -> fe_o, g.feed rate=1/s
  net gr: g.take -> {lst(p, "feed")}
  net s: s_i, {lst(p, "take")} -> s_o
}}

module GreenSeg<m = assembling-machine-2, hand = fast-inserter, belt = fast-transport-belt, under = fast-underground-belt, split = fast-splitter, pole = medium-electric-pole> box (0, 0) (23, 9) {{
  d = Literal<file="ents/science_green.ent", hand=$hand, belt=$belt, split=$split, pole=$pole> @(0, 0)''')
fk += [asm("ins", "inserter", 2, 5), asm("g", "iron-gear-wheel", 6, 5), asm("bt", "transport-belt", 10, 5)]
fk += [asm(n, "logistic-science-pack", 13 + 3 * i, 5) for i, n in enumerate(p)]
fk.append(f'''  port gc_i: in electronic-circuit @(0, 0, w)
  port gc_o: out electronic-circuit @(23, 0, e)
  port fe_i: in iron-plate @(0, 9, w)
  port fe_o: out iron-plate @(23, 9, e)
  port s_i: in logistic-science-pack @(23, 2, eR)
  port s_o: out logistic-science-pack @(0, 2, wR)
  net gc: gc_i -> gc_o, ins.feed rate=0.5/s
  net fe: fe_i -> fe_o, ins.feed rate=0.5/s, g.feed rate=1.5/s, bt.feed rate=0.25/s
  net gr: g.take -> ins.feed, bt.feed
  net i: ins.take -> {lst(p, "feed")}
  net b: bt.take -> {lst(p, "feed")}
  net s: s_i, {lst(p, "take")} -> s_o
}}

module BlueSeg<m = assembling-machine-2, hand = fast-inserter, belt = fast-transport-belt, under = fast-underground-belt, pole = medium-electric-pole> box (0, 0) (27, 15) {{
  d = Literal<file="ents/science_blue.ent", hand=$hand, belt=$belt, under=$under, pole=$pole> @(0, 0)''')
e = [f"e{i}" for i in range(1, 8)]; q = [f"q{i}" for i in range(1, 9)]
fk += [asm(n, "engine-unit", 1 + 3 * i, 4) for i, n in enumerate(e)]
fk += [asm("g", "iron-gear-wheel", 22, 4), asm("pi", "pipe", 25, 4)]
fk += [asm(n, "chemical-science-pack", 4 + 3 * i, 11) for i, n in enumerate(q)]
fk.append(f'''  port st_i: in steel-plate @(0, 0, w)
  port st_o: out steel-plate @(27, 0, e)
  port fe_i: in iron-plate @(0, 7, w)
  port fe_o: out iron-plate @(27, 7, e)
  port su_i, en_i: in sulfur | engine-unit @(0, 8, w)
  port su_o, en_o: out sulfur | engine-unit @(27, 8, e)
  port rc_i: in advanced-circuit @(0, 15, w)
  port rc_o: out advanced-circuit @(27, 15, e)
  port s_i: in chemical-science-pack @(27, 14, e)
  port s_o: out chemical-science-pack @(0, 14, w)
  net st: st_i -> st_o, {lst(e, "feed")}
  net fe: fe_i -> fe_o, g.feed rate=1/s, pi.feed rate=1/s
  net gr: g.take -> {lst(e, "feed")}
  net pp: pi.take -> {lst(e, "feed")}
  net su: su_i -> su_o, {lst(q, "feed")}
  net en any: en_i, {lst(e, "take")} -> en_o, {lst(q, "feed")}
  net rc: rc_i -> rc_o, {lst(q, "feed")}
  net s: s_i, {lst(q, "take")} -> s_o
}}

# n segments of each; r, g and b give a kind its own count. Growing is the same block with a larger count pasted at the same
# place: what stands is unchanged.
module Science<n = 1, r = $n, g = $n, b = $n, belt = fast-transport-belt, under = fast-underground-belt, split = fast-splitter> box (0, 0) (28 * $n + 6, 35) {{
  west = Literal<file="ents/science_west.ent", belt=$belt, under=$under, split=$split> @(0, 0)
  reds = Stack<cell=RedSeg, belt=$belt, n=$r, along=cu_o> @(7, 0)
  greens = Stack<cell=GreenSeg, belt=$belt, under=$under, split=$split, n=$g, along=gc_o> @(7, 9)
  blues = Stack<cell=BlueSeg, belt=$belt, under=$under, n=$b, along=st_o> @(7, 20)
  port copper: in copper-plate @(0, 0, w) rate=(0.6 * $r)/s
  port green: in electronic-circuit @(0, 9, w) rate=(0.5 * $g)/s
  port iron: in iron-plate @(0, 18, w) rate=(1.2 * $r + 2.25 * $g + 2 * $b)/s
  port steel: in steel-plate @(0, 20, w) rate=(0.5 * $b)/s
  port sulfur: in sulfur @(0, 27, w) rate=(0.25 * $b)/s
  port red: in advanced-circuit @(0, 35, w) rate=(0.75 * $b)/s
  port gp, rp: out logistic-science-pack | automation-science-pack @(0, 1, w)
  port bp: out chemical-science-pack @(0, 34, w) rate=(0.5 * $b)/s
  net cu: copper -> reds[0].cu_i
  net gc: green -> greens[0].gc_i
  net fe: iron -> reds[0].fe_i, greens[0].fe_i, blues[0].fe_i
  net st: steel -> blues[0].st_i
  net su: sulfur -> blues[0].su_i
  net rc: red -> blues[0].rc_i
  net r: reds[0].s_o -> rp
  net gr: greens[0].s_o -> gp
  net b: blues[0].s_o -> bp
}}
''')
open(os.path.join(K, "blocks", "science.fk"), "w").write("\n".join(fk))

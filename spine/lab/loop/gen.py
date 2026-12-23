"""writes the test designs: a, b whole nets by side (plain, buffer); c, d with hands the design places"""
W, H = 14, 6
S = {"n": f"box (0, 0) ({W}, 0)", "s": f"box (0, {H}) ({W}, {H})", "w": f"box (0, 1) (0, {H-1})", "e": f"box ({W}, 1) ({W}, {H-1})"}
def loop(kind, items="all"):
    ports = "\n".join(f"  port put_{k}: in {items} @cells {b}\n  port take_{k}: out {items} @cells {b}" for k, b in S.items())
    return f'''import Assembler, Requester from "machines.fk"
module Loop<belt = transport-belt>{kind} box (0, 0) ({W}, {H}) {{
  l = Literal<file="ents/ring.ent", belt=$belt> @(0, 0)
  r = Literal<file="ents/reader.ent", belt=$belt> @({W}, 3)
  set b: circuit_read_hand_contents = true
  set b: circuit_contents_read_mode = 2
{ports}
  port count: wire b.circuit
}}
'''
use = '''loop = Loop @(0, 0)
iron = Requester<item=iron-plate, count=100> @(-2, 3)
gear = Assembler<recipe=iron-gear-wheel> @(4, 3)
belts = Assembler<recipe=transport-belt> @(4, -3)
'''
for n, kind in (("a", ""), ("b", " buffer")):
    open(n + ".fk", "w", newline="\n").write("# The ring owns its belts and read tile; the router places every hand.\n" + loop(kind) + use + '''net iron: iron.take rate=2/s -> loop.put_w
net gears: gear.take -> loop.put_s
net g: loop.take_n -> gear.feed
net b: loop.take_n -> belts.feed
''')
L = 'limited "a hand onto the loop stops while the reader counts its limit"'
hands = '''import Onto from "../../sushi.fk"
'''
# c, d: one net on, one net off (plain, buffer). e, f: one net through the loop. g, h: hands placed, loop as the middle of one net
for n, kind, nets in (
  ("c", "", f"net put {L}: iron.take rate=2/s, gear.take -> loop.put_w, loop.put_s\nnet take {L}: loop.take_n -> gear.feed, belts.feed\n"),
  ("d", " buffer", f"net put {L}: iron.take rate=2/s, gear.take -> loop.put_w, loop.put_s\nnet take {L}: loop.take_n -> gear.feed, belts.feed\n"),
  ("e", "", f"net parts {L}: iron.take rate=2/s, gear.take, loop.take_n -> gear.feed, belts.feed, loop.put_w, loop.put_s\n"),
  ("f", " buffer", f"net parts {L}: iron.take rate=2/s, gear.take, loop.take_n -> gear.feed, belts.feed, loop.put_w, loop.put_s\n")):
    open(n + ".fk", "w", newline="\n").write(f"# variant {n}\n" + loop(kind) + use + nets)
# hands placed by hand, by the machines: the present style, for the loop module to be judged against
open("ents/hands.ent", "w", newline="\n").write("# iron on (from the west), gear's two hands, the belt maker's hand\non: inserter -1,3 W\nin: inserter 4,1 N\nout: inserter 4,5 N\nbelt: inserter 4,-1 S\n")
for n, kind, nets in (
  ("g", "", f"net parts {L}: iron.take rate=2/s, gear.take -> gear.feed, belts.feed\n"),
  ("h", "", f"net parts {L}: iron.take rate=2/s, gear.take, loop.take_n -> gear.feed, belts.feed, loop.put_w, loop.put_s\n"),
  ("i", "", f"net put {L}: iron.take rate=2/s, gear.take -> loop.put_w, loop.put_s\nnet take {L}: loop.take_n -> gear.feed, belts.feed\n"),
  ("j", " buffer", f"net put {L}: iron.take rate=2/s, gear.take -> loop.put_w, loop.put_s\nnet take {L}: loop.take_n -> gear.feed, belts.feed\n")):
    open(n + ".fk", "w", newline="\n").write(f"# variant {n}\n" + loop(kind) + use + 'hands = Literal<file="ents/hands.ent"> @(0, 0)\n' + nets)
one = f"net parts {L}: iron.take rate=2/s, gear.take, loop.take_n -> gear.feed, belts.feed, loop.put_w, loop.put_s\n"
HANDS = 'hands = Literal<file="ents/%s.ent"> @(0, 0)\n'
wr = lambda n, s: open(n + ".fk", "w", newline="\n").write(f"# variant {n}\n" + s)
wr("k", loop("") + use + one)                       # the router's hands, let into the loop's area
wr("l", loop(" buffer") + use + one)
wr("o", loop(" buffer") + use + HANDS % "hands" + one)  # placed hands, the loop a buffer: the sushi-end finding goes?
# what must fail: the belt maker's hand gone; the gears' way onto the loop gone
for n, gone in (("p", "belt"), ("q", "out")):
    open(f"ents/{n}.ent", "w", newline="\n").write("".join(x for x in open("ents/hands.ent") if not x.startswith(gone + ":")))
    wr(n, loop("") + use + HANDS % n + one)
# the ring from its width and height: four sides, each a stack of tiles that ends before the next one's corner
RING = """import Assembler, Requester from "machines.fk"
module Tile<belt> box (0, 0) (0, 0) {
  t = Literal<file="ents/tile.ent", belt=$belt> @(0, 0)
  port i: in all @(0, 0, w)
  port o: out all @(0, 0, e)
}
# clockwise from (0, 0) to (w, h); the reader is the east side's first tile
module Loop<w, h, belt = transport-belt> box (0, 0) ($w, $h) {
  top = Stack<cell=Tile, n=$w, belt=$belt, along=o> @(0, 0)
  r = Literal<file="ents/reader.ent", belt=$belt> @($w, 0)
  east = Stack<cell=Tile, n=$h - 1, belt=$belt, along=o> @($w, 1, rot 1)
  south = Stack<cell=Tile, n=$w, belt=$belt, along=o> @($w, $h, rot 2)
  west = Stack<cell=Tile, n=$h, belt=$belt, along=o> @(0, $h, rot 3)
  set b: circuit_read_hand_contents = true
  set b: circuit_contents_read_mode = 2
  port put_n: in all @cells box (0, 0) ($w, 0)
  port take_n: out all @cells box (0, 0) ($w, 0)
  port put_s: in all @cells box (0, $h) ($w, $h)
  port take_s: out all @cells box (0, $h) ($w, $h)
  port put_w: in all @cells box (0, 1) (0, $h - 1)
  port take_w: out all @cells box (0, 1) (0, $h - 1)
  port put_e: in all @cells box ($w, 1) ($w, $h - 1)
  port take_e: out all @cells box ($w, 1) ($w, $h - 1)
  port count: wire b.circuit
}
"""
for n, w in (("s", 14), ("t", 21)):
    wr(n, RING + use.replace("Loop @", f"Loop<w={w}, h=6> @") + HANDS % "hands" + one)
# the module as it would be used: sized, a buffer, its count wired to the hands that put onto it
ring = RING.replace('import Assembler, Requester from "machines.fk"\n', "").replace("module Loop<w, h, belt = transport-belt>", "module Loop<w, h, belt = transport-belt> buffer")
open("loop.fk", "w", newline="\n").write("# A belt ring as one big chest: it owns its belts and the tile that counts them. Whatever puts on it or takes off it stands\n# outside (or in its middle) with its own hand. One ring is one belt, so everything on it is one net, `limited`.\n" + ring)
wr("use", f'''import Assembler, Requester from "machines.fk"
import Provider from "machines.fk"
import Onto from "../../sushi.fk"
import Loop from "loop.fk"
param w = 14
loop = Loop<w=$w, h=6> @(0, 0)
iron = Requester<item=iron-plate, count=100> @(-2, 3)
gear = Assembler<entity=assembling-machine-1, recipe=iron-gear-wheel> @(4, 3)
belts = Assembler<entity=assembling-machine-1, recipe=transport-belt> @(4, -3)
store = Provider @(4, -6)
iron_on = Onto<item=iron-plate, limit=20> @(-1, 3, rot 3)
gear_on = Onto<item=iron-gear-wheel, limit=10> @(4, 5)
off = Literal<file="ents/off.ent"> @(0, 0)
wire count red: loop.count -> iron_on.gate, gear_on.gate
net parts {L}: iron.take rate=0.8/s, gear.take, loop.take_n -> gear.feed, belts.feed, loop.put_w, loop.put_s
net made: belts.take -> store.fill
''')
open("ents/off.ent", "w", newline="\n").write("# the gears' hand and the belt maker's, off the ring's top run; the belts into their chest\nin: inserter 4,1 N\nbelt: inserter 4,-1 S\nout: inserter 4,-5 S\n")

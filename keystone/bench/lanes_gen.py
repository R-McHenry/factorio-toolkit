"""Writes the lane pieces: python3.12 keystone/bench/lanes_gen.py -> keystone/blocks/ents/lanes_*.ent. All flow south.
Places are columns 0..3 of a group and columns beside them are free cells; what x a file counts from is said in it."""
import os
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "blocks", "ents")
B, U, S = "$belt", "$belt.underground", "$belt.splitter"
def belt(x, y, d): return f"{B} {x},{y} {d}"
def split(x, y, d, more=""): return f"{S} {x},{y} {d}{more}"      # x: the lower column (facing S); y: the higher row (facing E)
def ug(x, y, d, end): return f"{U} {x},{y} {d} ug={end}"
def write(name, head, lines):
    open(os.path.join(D, name), "w").write("".join(f"# {h}\n" for h in head) + "\n".join(lines) + "\n")

# four places balanced, any of them fed or drawn: two rounds of splitters, the outputs re-ordered, a third round. 5 x 11.
L = [split(0, 0, "S"), split(2, 0, "S")]
L += [belt(0,1,"S"), belt(1,1,"S"), ug(2,1,"S","in"), belt(3,1,"E"), belt(4,1,"S")]
L += [belt(0,2,"S"), belt(1,2,"E"), belt(2,2,"E"), belt(3,2,"S"), belt(4,2,"S")]
L += [belt(0,3,"S"), ug(2,3,"S","out"), belt(3,3,"S"), belt(4,3,"S")]
L += [belt(0,4,"S"), belt(1,4,"S"), belt(2,4,"W"), belt(3,4,"S"), belt(4,4,"S")]
L += [split(0, 5, "S"), split(3, 5, "S")]
L += [belt(0,6,"S"), belt(1,6,"E"), belt(2,6,"S"), belt(3,6,"S"), belt(4,6,"S")]
L += [belt(0,7,"S"), ug(2,7,"S","in"), belt(3,7,"S"), belt(4,7,"S")]
L += [belt(0,8,"S"), belt(1,8,"S"), belt(2,8,"W"), belt(3,8,"W"), belt(4,8,"S")]
L += [belt(0,9,"S"), belt(1,9,"S"), ug(2,9,"S","out"), belt(3,9,"S"), belt(4,9,"W")]
L += [split(0, 10, "S"), split(2, 10, "S")]
write("lanes_balance4.ent", ["four places of one item balanced: in north of row 0 at x 0..3, out south of row 10 at x 0..3."], L)

# maker i: in from the west on row 3i+1; its two sides evened (split, then side-loaded from both sides), then east to
# column 4+3-i and south to row 10. The balancer stands at x 4, row 11. A maker from the east is the same, mirrored about
# the places (x -> 11 - x: in at 11,3i+1, out south of column 4+i), so maker i of the two sides stands on different lanes.
OTHER = {"E": "W", "W": "E", "S": "S", "N": "N"}
def mirror(line):
    kind, at, d, *more = line.split()
    x, y = map(int, at.split(","))
    if kind == S and d == "E":      # an east-facing splitter is named by its lower-on-screen cell, a west-facing by its upper
        y -= 1
    assert not (kind == S and d != "E")
    return " ".join([kind, f"{11 - x},{y}", OTHER[d], *more])
for i in range(4):
    t, c = 3 * i + 1, 4 + 3 - i
    L = [belt(0,t,"E"), split(1, t+1, "E"), belt(2,t-1,"E"), belt(2,t,"N"), belt(2,t+1,"E"),
         belt(3,t-1,"S"), belt(3,t,"E"), belt(3,t+1,"N")]
    L += [belt(x, t, "E") for x in range(4, c)] + [belt(c, t, "S")] + [belt(c, y, "S") for y in range(t + 1, 11)]
    write(f"lanes_maker{i}.ent", [f"maker {i} of a join: in at 0,{t} from the west, out south of {c},10."], L)
    write(f"lanes_maker_e{i}.ent", [f"maker {i} of a join from the east: in at 11,{t}, out south of {11 - c},10."], [mirror(l) for l in L])

# the tap's staircase: four splitters that gather the group toward the user's side and hand the user the first belt, then
# one turn into the free cell, where the block ends: the net that takes the belt on tunnels under what lies beyond.
L = []
for y, hi in enumerate((3, 2, 1, 0)):
    L.append(split(hi, y, "S", " output_priority=right"))
    L += [belt(1 + p, y, "S") for p in range(4) if p not in (hi, hi - 1)]
L += [belt(0,4,"W")]
write("lanes_tap_w.ent", ["a tap to the west: places 0..3 at x 1..4 in north of row 0, out south of row 3; the user's belt at 0,4."], L)
L = []
for y, hi in enumerate((1, 2, 3, 4)):
    L.append(split(hi - 1, y, "S", " output_priority=left"))
    L += [belt(p, y, "S") for p in range(4) if p not in (hi, hi - 1)]
L += [belt(4,4,"E")]
write("lanes_tap_e.ent", ["a tap to the east: places 0..3 at x 0..3 in north of row 0, out south of row 3; the user's belt at 4,4."], L)

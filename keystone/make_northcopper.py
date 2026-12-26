"""The next copper: home's is gone by hour 6, the far field (520,-160) by hour 65 of the play from the kit (90 in the chain, where units fell to seventeen a minute), and every launch, yellow pack and yard of Ram's cable hangs on it. The only other field known, 0,-240: 431,000, twice that for big drills. Four of them round one belt, a port, two stands of guns, a hundred cells south and a hundred and eighty east to the head of the smelters' two ore lines, over the coal and under them, half to each.
Nests stand between: a port and stands in the north-west (their places are make_artillery.py's), a strike from there and one from the field's own port come first. The way: lab/northcopper.py. Writes out/nc_port.fkp, nc_mine.fkp, nc_way.fkp."""
import json
from base import *
sys.path.insert(0, os.path.join(HERE, "lab"))
from way import pieces
J = json.load(open(os.path.join(HERE, "ents", "northcopper.json")))
def write(name, E, W=()): open(os.path.join(OUT, name + ".fkp"), "w").write(f"fkp 3 {name}\n" + "".join(f"e {l}\n" for l in E) + "".join(f"w 0 copper {w}\n" for w in W)); print(name, len(E))
def arm(k, x, y): return [f"  nc{k}: paste out/guns12.fkp @{x},{y} ghosts force", "  at +2m", f"  game --file lua/arm.lua {x - 1},{y - 1},{x + 7},{y + 5} firearm-magazine=15 better=piercing-rounds-magazine"]
NW, NC = (76, -140), tuple(J["at"]); G = json.load(open(os.path.join(HERE, "ents", "art_guns.json")))["nw"]
def plan():
    """A port and three stands in the north-west, a strike from it, the field's own port, a strike from there, then the mine and its way."""
    from make_mines import clear
    return ["[ # the next copper field (make_northcopper.py)", "  at +30m      # the ground early, while it is empty", "  nc_o: paste out/art_nw_port.fkp @0,0 ghosts force", "  when built nc_o and have gun-turret >= 60"] + [l for k, (x, y) in enumerate(G) for l in arm(k + 2, x, y)] + ["  when built nc2 and built nc3 and built nc4"] + clear(NW) + [
        "  nc_p: paste out/nc_port.fkp @0,0 ghosts force", "  when built nc_p and have gun-turret >= 60"] + [l for k, (x, y) in enumerate(J["stands"]) for l in arm(k, x, y)] + ["  when built nc0 and built nc1"] + clear(NC) + [
        "  when built bc and have big-mining-drill >= 4 and have transport-belt >= 300", "  nc_m: paste out/nc_mine.fkp @0,0 ghosts force", "  nc_w: paste out/nc_way.fkp @0,0 ghosts force", "  when built nc_m and built nc_w", "  game --file out/cargo_yard.lua hub=swallow trip=0 as=yardd", "  save northcopper", "]"]
# fourteen of the way's belts, x 93 to 106, lay in no port's reach: the mine stood full and still from hour 60 to 76, and the yard's cable wanted copper
# Home's first copper field still holds 75,000 under the old furnaces and drills; two big drills take twice that out of it and a fifth, into chests, and seven hundred idle carriers bring it to the head of the north's belt
HOME = ["[ when built nc_w and have big-mining-drill >= 2 and have speed-module >= 8 and have bulk-inserter >= 3 and have requester-chest >= 3      # (make_northcopper.py)", "  paste out/homecopper.fkp @0,0 ghosts force", "]"]
# the two melters of the structures' foundries hang on the far mine's ore alone, upstream of where this one joins: at hour 87 they stood dry beside its full belt
MELT = ["[ when built nc_w and have splitter >= 1      # (make_northcopper.py)", "  paste out/nc_melt.fkp @0,0 ghosts force", "]"]
GAP = ["[ # a port over the way's middle (make_northcopper.py)", "  when built nc_o and have roboport >= 1 and have big-electric-pole >= 2", "  paste out/nc_gap.fkp @0,0 ghosts force", "]"]
if __name__ == "__main__":
    from make_mines import ask
    fast = "items='[{\"id\":{\"name\":\"speed-module\"},\"items\":{\"in_inventory\":[" + ",".join('{"inventory":2,"stack":%d}' % k for k in range(4)) + "]}}]'"
    write("homecopper", [f"a big-mining-drill -48,28 S {fast}", "ac passive-provider-chest -48,31", f"b big-mining-drill -41,37 S {fast}", "bc passive-provider-chest -41,40", "old medium-electric-pole 205,-87", "p medium-electric-pole 205,-91"]
          + [q for y in (-94, -93, -92) for q in (f"i{y} bulk-inserter 205,{y} E", f"c{y} requester-chest 206,{y} " + ask([("copper-ore", 600)]))], ["old p"])
    write("nc_melt", ["y splitter 203,-91 S"] + [f"b{y} transport-belt 203,{y} S" for y in range(-90, -85)])
    write("nc_gap", ["s big-electric-pole 165,-190", "a big-electric-pole 138,-192", "b big-electric-pole 118,-194", "p roboport 115,-194"], ["s a", "a b"])
    c, n = J["poles"], J["port"]; i = min(range(len(c)), key=lambda i: abs(c[i][0] - J["at"][0]) + abs(c[i][1] - J["at"][1]))
    write("nc_port", ["o medium-electric-pole 73,-141"] + [f"p{k} medium-electric-pole {x},{y}" for k, (x, y) in enumerate(c)] + ["z medium-electric-pole 25,-213"] + [f"q{k} medium-electric-pole {x},{y}" for k, (x, y) in enumerate(n)] + ["q medium-electric-pole %d,%d" % (J["at"][0] + 2, J["at"][1]), "r roboport %d,%d" % tuple(J["at"])],
          [f"{a} {b}" for a, b in zip(["o"] + [f"p{k}" for k in range(len(c))], [f"p{k}" for k in range(len(c))] + ["z"])] + [f"{a} {b}" for a, b in zip([f"p{i}"] + [f"q{k}" for k in range(len(n))], [f"q{k}" for k in range(len(n))] + ["q"])])
    write("nc_mine", ["a big-mining-drill 21,-216 E", "b big-mining-drill 27,-216 W", "c big-mining-drill 21,-210 E", "d big-mining-drill 27,-210 W"] + [f"m{y} transport-belt 24,{y} S" for y in range(-218, -205)])
    E = pieces("w", [tuple(map(lambda v: tuple(v) if isinstance(v, list) else v, s)) for s in J["way"]])
    E += ["ua underground-belt 204,-83 S ug=in", "ub underground-belt 204,-81 S ug=out", "va fast-underground-belt 204,-80 S ug=in", "vb fast-underground-belt 204,-74 S ug=out"] + [f"x{y} transport-belt 204,{y} S" for y in range(-73, -70)] + ["y splitter 204,-70 S"]
    E += [f"a{y} transport-belt 204,{y} S" for y in range(-69, -66)] + ["ae transport-belt 204,-66 W", "af transport-belt 203,-66 W"] + [f"b{y} transport-belt 205,{y} S" for y in range(-69, -60)] + ["be transport-belt 205,-60 W", "bf underground-belt 204,-60 W ug=in", "bg underground-belt 200,-60 W ug=out", "bh transport-belt 199,-60 W"]
    write("nc_way", E)

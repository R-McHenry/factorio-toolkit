"""Sixteen labs on Gleba. Its packs are worth what is left of their hour, and on Nauvis they came three quarters gone: a load of eight hundred made half a study of five hundred. No other pack spoils, so those fly to Gleba, and what Gleba makes is studied where it is made, 33 a minute; the way to the edge eats 12,000 of them.
Two blocks west of the works, on dry ground inside the north-west port's reach: a row of labs, hands, chests, hands, labs; each chest feeds the lab above and the one below. Writes out/glabs_a.fkp, glabs_b.fkp (mark: when a stands, the load is down) and out/cargo_glabs.lua."""
from base import *
from make_m10 import goods
FAR = {"metallurgic-science-pack": "vulcanus", "electromagnetic-science-pack": "fulgora"}
HOME = ["automation-science-pack", "logistic-science-pack", "chemical-science-pack", "space-science-pack", "production-science-pack", "utility-science-pack", "military-science-pack"]
ASK = {**{p: 100 for p in HOME + list(FAR) + ["cryogenic-science-pack"]}, "agricultural-science-pack": 10}
FIL = "request_filters='{\"sections\":[{\"filters\":[" + ",".join('{"comparator":"=","count":%d,"index":%d,"name":"%s","quality":"normal"}' % (n, i + 1, p) for i, (p, n) in enumerate(ASK.items())) + "],\"index\":1}]}'"
MOD = "items='[{\"id\":{\"name\":\"productivity-module\"},\"items\":{\"in_inventory\":[{\"inventory\":3,\"stack\":0},{\"inventory\":3,\"stack\":1}]}}]'"      # two in each lab: eight packs in a hundred less of every kind, and the labs are twice as fast as Gleba's packs come
def block(cells, y, poles, tag):      # (lab's middle x, chest's x), the chests' row
    out = []
    for i, (x, c) in enumerate(cells):
        out += [f"{tag}u{i} lab {x},{y - 3} {MOD}", f"{tag}d{i} lab {x},{y + 3} {MOD}", f"{tag}c{i} requester-chest {c},{y} {FIL}", f"{tag}i{i} fast-inserter {c},{y - 1} S", f"{tag}j{i} fast-inserter {c},{y + 1} N"]
    return out + [f"{tag}p{i} medium-electric-pole {px},{py}" for i, (px, py) in enumerate(poles)]
WEST = block([(x, x) for x in (-121, -118, -115, -112)], -282, [(-119, -282), (-113, -282)], "w")
EAST = block([(-105, -105), (-102, -102)], -288, [(-108, -289), (-104, -288)], "e") + block([(-105, -105), (-102, -103)], -279, [(-104, -279)], "f") + ["old medium-electric-pole -102,-278"]
GOODS = {"lab": 16, "productivity-module": 32, "requester-chest": 8, "fast-inserter": 16, "medium-electric-pole": 6}
lua = lambda d: "{" + ", ".join(f'["{k}"] = {v}' for k, v in d.items()) + "}"
def cargo():
    src = open(os.path.join(OUT, "cargo_gleba.lua")).read(); i, j = src.index("local TRIPS = {"), src.index("local FROM = ")
    trips = {"labs": GOODS, "stock": {**{p: 1000 for p in HOME + list(FAR) + ["cryogenic-science-pack"]}}, "load": {**{p: 1800 for p in HOME}, **{p: 1000 for p in FAR}}, "fiber": {"carbon-fiber": 100}, "plates": {"iron-plate": 3000}}
    return src[:i] + "local TRIPS = {" + ", ".join(f'["{k}"] = {lua(v)}' for k, v in trips.items()) + "}\n" + src[j:]
def margin():
    """Two rockets of plates more, by a line of their own: over two hours of a round that waited for calcite she came home with 152 rounds left."""
    r = next(l for l in plan()[0] if "route.lua" in l); assert "iron-plate>3800" in r
    return ["[ # two rockets of plates more for the freighter: over a round of two hours, waiting for calcite, she came home with 152 rounds left", "  when finished @56,-106 >= 20", "  game --file out/cargo_yard.lua hub=swallow trip=round as=round2", r.replace("iron-plate>3800", "iron-plate>5200"), "]"]
def swap():
    """Productivity in the four processing units' plants (13 more in a hundred from the same copper, all the far field's drills give) and the four silos (16 rockets for 14): with twenty units a rocket's fifth the freighter stood an hour and a half at home for each round. Power: 41 MW of 110 are used."""
    return ["[ # productivity where the rockets are made of it", "  when finished @56,-106 >= 20 and have productivity-module < 30", "  at +1m"] + goods("b", "productivity-module", 0, [("electronic-circuit", 200)], [("advanced-circuit", 200)])[:-1] + ["  when have productivity-module >= 36", "  game --file lua/swapmods.lua productivity-module recipe=processing-unit", "  game --file lua/swapmods.lua productivity-module name=rocket-silo", "  recipe @286,190 assembling-machine-2 requester-chest", "]"]
def copper():
    """Four big drills at the north and the south end of the far copper, whose small ones stand on worked-out ground beside rich: ore is what the units, the structures and with them every launch wait for. Vulcanus has sixteen in store. And no more foundries: the list for purple's eighteen would fetch them again each round."""
    pad = "  request @38,157 cargo-landing-pad space-science-pack=6000 " + PACKS + " carbon-fiber=200 calcite=3000 tungsten-plate=1200"
    return ["[ # big drills for the far copper (make_glabs.py, copper)", "  when finished @56,-106 >= 20 and done j", "  game --file out/cargo_yard.lua hub=swallow trip=lime as=yardv", "  game --file out/cargo_yard.lua hub=swallow trip=drills as=yardd", pad + " big-mining-drill=5",
      "  when have big-mining-drill >= 4", "  bc: paste out/bigcopper.fkp @0,0 ghosts force", "  when built bc", "  game --file out/cargo_yard.lua hub=swallow trip=0 as=yardd", pad, "]"]
def plan():
    """The plan's lines. The pad's own stock and the ship's load each lie in a list of their own; the packs of Gleba stay there."""
    L = "  game --file out/cargo_glabs.lua "
    bays = ["[ # and two bays more for it all: seven kinds from home, eighteen hundred each, filled her 239 slots to the last four", "  when finished @56,-106 >= 5", "  when have cargo-bay >= 2", "  game --file lua/wider.lua surface=platform-2 box=-20,6,-17,13", "  at +5m", "  paste out/wider3.fkp @0,0 ghosts on platform-2", "]"]
    mods = ["[ # thirty-two productivity modules for them", "  when made requester-chest >= 122", "  at +1m"] + goods("b", "productivity-module", 40, [("electronic-circuit", 200)], [("advanced-circuit", 200)]) + ["  recipe @286,190 assembling-machine-2 requester-chest", "]"]
    stone = ["[ # a big drill on home's stone, which takes half as much out of the ground for a piece: purple eats twelve a pack, a hundred thousand for the way to the edge, and in the chain the field ran dry with half of it made", "  when built b and have big-mining-drill >= 1", "  paste out/quarry_big.fkp @0,0 ghosts force", "]"]
    lime = ["[ # big drills into the middle of Vulcanus' calcite: Spine's four small ones stand on its edge and are done after 29,000; in the chain the foundries there and the freighter over them stood still from hour 69 on", "  when have foundry >= 5", "  paste out/calcite_big.fkp @0,0 ghosts on vulcanus", "]"] + [
      "[ # Gleba's spider goes and stands in the west till Albatross comes for it: beside the egg cells it died in the chain, an hour after the works stood, in the one bad hatching there was; no other one can be had, and Aquilo's landing hangs on it", "  at +10m", "  game --file spider.lua go -90,-290 -126,-276 unit=spider-g", "]"]
    return bays + mods + stone + ["[ # sixteen labs on Gleba, whose packs do not keep (make_glabs.py), when purple works", "  when finished @56,-106 >= 5", L + "hub=swallow trip=labs as=glabs", L + "pad=-84,-278 trip=labs as=glabs", "  ga: paste out/glabs_a.fkp @0,0 ghosts force on gleba", "  gb: paste out/glabs_b.fkp @0,0 ghosts force on gleba",
      L + "pad=-84,-278 trip=stock as=packs", L + "hub=swallow trip=load as=packs", L + "hub=swallow trip=fiber as=home3      # and none of Gleba's packs go home", L + "hub=swallow trip=plates as=round      # and plates for the press: with three and a half thousand she came home from the packs' round with four rounds left", 
      "  game --file " + threeround([("low-density-structure", 200), ("processing-unit", 200), ("rocket-fuel", 200), ("chemical-science-pack", 900), ("space-science-pack", 900)], "calcite>1900,", full=True).replace("iron-plate>2400", "iron-plate>3800"),
      "  when built ga", L + "hub=swallow trip=0 as=glabs", "  when built gb", L + "pad=-84,-278 trip=0 as=glabs", "  save glabs", "]"], lime
if __name__ == "__main__":
    for n, E in (("a", EAST), ("b", WEST)):
        ids = [l.split()[0] for l in E]; pol = [i for i in ids if "p" in i and "medium" in next(l for l in E if l.startswith(i + " "))] 
        w = [("ep0", "ep1"), ("ep1", "fp0"), ("fp0", "old")] if n == "a" else [("wp0", "wp1"), ("wp1", "far")]
        extra = [] if n == "a" else ["far medium-electric-pole -108,-289"]
        open(os.path.join(OUT, f"glabs_{n}.fkp"), "w").write(f"fkp 3 glabs_{n}\n" + "".join(f"e {l}\n" for l in E + extra) + "".join(f"w 0 copper {p} {q}\n" for p, q in w)); print(n, len(E))
    open(os.path.join(OUT, "quarry_big.fkp"), "w").write("fkp 3 quarry_big\ne d big-mining-drill 69,-22 S\n")
    big = [f"d{k} big-mining-drill {x},{y} {d}" for k, (x, y, d) in enumerate([(162, 79, "S"), (162, 85, "N"), (168, 79, "S"), (168, 85, "N")])] + [f"b{x} transport-belt {x},82 W" for x in range(154, 171)] + ["p0 medium-electric-pole 154,80", "p1 medium-electric-pole 159,81", "p2 medium-electric-pole 165,81"]
    open(os.path.join(OUT, "calcite_big.fkp"), "w").write("fkp 3 calcite_big\n" + "".join(f"e {l}\n" for l in big) + "w 0 copper p0 p1\nw 0 copper p1 p2\n")
    open(os.path.join(OUT, "bigcopper.fkp"), "w").write("fkp 3 bigcopper\ne a big-mining-drill 541,-159 S\ne b big-mining-drill 547,-159 S\ne c big-mining-drill 542,-132 N\ne d big-mining-drill 548,-132 N\n")
    open(os.path.join(OUT, "wider3.fkp"), "w").write("fkp 3 wider3\ne a cargo-bay -18,8\ne b cargo-bay -18,12\n")
    open(os.path.join(OUT, "cargo_glabs.lua"), "w").write(cargo())

"""Writes feed.fk: home's belts into the heads of the bus's lanes (x 72..108, y 40), a small maker of green circuits
beside them, and the benches the works has none of, on the trunk's east end; routes it off what stands at minute 80 and
off works.fkp -> feed.fkp            python3.12 keystone/opening/works/feed.py"""
import collections, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); OP = os.path.dirname(HERE); ROOT = os.path.dirname(os.path.dirname(OP))
sys.path.insert(0, ROOT)
from fk.api import *
CAT = Catalog.load()
HEADS = {"iron-plate": (72, 73, 74, 75), "copper-plate": (78, 79), "electronic-circuit": (84,), "steel-plate": (90,), "stone-brick": (108,)}
# benches the works has none of: recipe -> machines; and their storage chests, three goods at most to one
EXTRA = {"pipe": 2, "steam-engine": 1, "boiler": 1, "burner-inserter": 1, "inserter": 1, "long-handed-inserter": 1, "pipe-to-ground": 1,
         "assembling-machine-1": 1, "chemical-plant": 1, "oil-refinery": 1, "pumpjack": 1, "firearm-magazine": 2, "iron-chest": 1}
CHESTS = [["steam-engine", "boiler", "burner-inserter"], ["pipe-to-ground", "long-handed-inserter", "assembling-machine-1"],
          ["chemical-plant", "oil-refinery", "pumpjack"], ["firearm-magazine"], ["inserter", "iron-chest"]]
LIMITS = {"steam-engine": 86, "boiler": 43, "burner-inserter": 43, "pipe-to-ground": 46, "long-handed-inserter": 19, "assembling-machine-1": 11,
          "chemical-plant": 2, "oil-refinery": 2, "pumpjack": 3, "firearm-magazine": 1000, "inserter": 48, "iron-chest": 14}
ENT = {}
def ent(name, text):
    open(os.path.join(HERE, name), "w").write(text)

def design():
    src = ['import Assembler, Chest, Requester from "machines.fk"', ""]
    ent("one.ent", "m: $entity 0,0\n")
    src.append('''module Source<entity, item> box (0, 0) (0, 0) {
  m = Literal<file="one.ent", entity=$entity> @(0, 0)
  port take: out $item @cells (0, 0)
}''')
    srcs, sinks = collections.defaultdict(list), collections.defaultdict(list)
    def module(name, box, lines, port):
        ent(name + ".ent", "\n".join(lines) + "\n")
        src.append(f'module {name} box {box[0]} {box[1]} {{\n  l = Literal<file="{name}.ent"> @(0, 0)\n  {port}\n}}')
    inst = []
    # home's taps: the north iron trunk goes on from (17,51), the other by a splitter off its way north, copper off the
    # belt to the science
    module("TapA", ((17, 51), (17, 51)), ["a: transport-belt 17,51 E"], "port out: out iron-plate @(17, 51, e)")
    module("TapB", ((22, 3), (23, 4)), ["sp: splitter 23,4 N output_priority=right", "b: transport-belt 23,3 N"], "port out: out iron-plate @(23, 3, n)")
    module("TapC", ((10, -45), (11, -44)), ["sp: splitter 10,-44 E output_priority=left", "b: transport-belt 11,-45 E"], "port out: out copper-plate @(11, -45, e)")
    inst += ["ta = TapA @(0, 0)", "tb = TapB @(0, 0)", "tc = TapC @(0, 0)"]
    srcs["iron-plate"] += ["ta.out rate=8/s", "tb.out rate=6/s"]; srcs["copper-plate"] += ["tc.out rate=6/s"]
    # home's chests as sources of steel and brick; the steel columns it cut are fed again
    inst += ["st = Source<entity=passive-provider-chest, item=steel-plate> @(13, 55)", "br = Source<entity=storage-chest, item=stone-brick> @(57, 10)"]
    srcs["steel-plate"] += ["st.take rate=1/s"]; srcs["stone-brick"] += ["br.take rate=1/s"]
    ent("steelfeed.ent", "a: transport-belt 7,52 S\nb: transport-belt 27,54 S\n")
    inst.append('steelfeed = Literal<file="steelfeed.ent"> @(0, 0)')
    for item, xs in HEADS.items():
        for x in xs:
            name = f"Head{x}"
            if x == 75:
                # the benches the works has none of take their iron here, before the lane does: left of south is east
                module(name, ((75, 38), (76, 39)), ["sp: splitter 75,38 S output_priority=left", "b: transport-belt 75,39 S", "c: transport-belt 76,39 E"],
                       "port in: in iron-plate @(75, 38, n)\n  port out: out iron-plate @(76, 39, e)")
                inst.append(f"h{x} = {name} @(0, 0)")
                sinks[item].append(f"h{x}.in")
                continue
            module(name, ((x, 39), (x, 39)), [f"b: transport-belt {x},39 S"], f"port in: in {item} @({x}, 39, n)")
            inst.append(f"h{x} = {name} @(0, 0)")
            sinks[item].append(f"h{x}.in")
    # green circuits: three of cable, two of circuits, beside the lane's head
    for i, (x, y) in enumerate(((84, 22), (90, 22), (96, 22))):
        inst.append(f"cab{i} = Assembler<entity=assembling-machine-1, recipe=copper-cable> @({x}, {y})")
    for i, (x, y) in enumerate(((87, 30), (94, 30))):
        inst.append(f"gc{i} = Assembler<entity=assembling-machine-1, recipe=electronic-circuit> @({x}, {y})")
    sinks["copper-plate"] += ["cab0.feed", "cab1.feed", "cab2.feed"]
    sinks["iron-plate"] += ["gc0.feed", "gc1.feed"]
    src_gc = ["gc0.take", "gc1.take"]
    srcs["electronic-circuit"] += src_gc
    nets_extra = ["net cb: cab0.take rate=1.3/s, cab1.take rate=1.3/s, cab2.take rate=1.3/s -> gc0.feed, gc1.feed"]
    # the benches on the trunk's east end
    rows = {"iron-plate": 140, "iron-gear-wheel": 143, "electronic-circuit": 146, "steel-plate": 149, "stone-brick": 158}
    tr_src = collections.defaultdict(list); tr_sink = collections.defaultdict(list)
    lines = [f"b{y}: transport-belt 415,{y} E" for y in rows.values()]
    ports = "\n  ".join(f"port i{y}: in {item} @(415, {y}, w)\n  port o{y}: out {item} @(415, {y}, e)" for item, y in rows.items())
    module("Trunk", ((415, 140), (415, 158)), lines, ports)
    inst.append("tr = Trunk @(0, 0)")
    slots = iter([(x, y) for y in (98, 108, 118, 128) for x in (340, 351, 362, 373, 384, 395)])
    benches = {}
    for good, n in EXTRA.items():
        for i in range(n):
            nm = "m_" + good.replace("-", "_") + (f"_{i}" if n > 1 else "")
            x, y = next(slots)
            inst.append(f"{nm} = Assembler<entity=assembling-machine-1, recipe={good}> @({x}, {y})")
            benches.setdefault(good, []).append(nm)
    for k, goods in enumerate(CHESTS):
        x, y = next(slots)
        inst.append(f"box{k} = Chest<entity=storage-chest> @({x}, {y})")
    x, y = next(slots)
    inst.append(f"furn = Requester<item=stone-furnace, count=20> @({x}, {y})")
    for good, ns in benches.items():
        for nm in ns:
            for g in CAT.recipe(good)["ingredients"]:
                tr_sink[g["name"]].append(f"{nm}.feed")
            tr_src[good].append(f"{nm}.take")
    tr_src["stone-furnace"] = ["furn.take rate=0.2/s"]
    where = {g: f"box{k}" for k, goods in enumerate(CHESTS) for g in goods}
    for item in sorted(set(tr_src) | set(where)):
        so, si = tr_src.get(item, []), list(tr_sink.get(item, []))
        if item in where:
            si.append(f"{where[item]}.fill")
        if so and si and item not in rows:
            nets_extra.append(f"net x_{item.replace('-', '_')}: {', '.join(so)} -> {', '.join(si)}")
    for item, y in rows.items():
        si = tr_sink.get(item, [])
        if si and item == "iron-plate":
            nets_extra.append("net extra_iron: h75.out rate=4/s -> " + ", ".join(si))
        elif si:
            nets_extra.append(f"net tr_{item.replace('-', '_')}: tr.o{y} rate=4/s -> {', '.join(si)}")
    src.append("")
    src.append("box (-20, -52) (490, 200)")
    src += inst
    for item in srcs:
        nets_extra.append(f"net {item.replace('-', '_')}: {', '.join(srcs[item])} -> {', '.join(sinks[item])}")
    # ports: the works' chests and the extra benches in a roboport's logistic reach
    ent("ports.ent", "a: roboport 125,102\nb: roboport 200,128\nc: roboport 295,184\nd: roboport 345,184\ne: roboport 395,184\nf: roboport 345,115\ng: roboport 395,115\n")
    src.append('ports = Literal<file="ports.ent"> @(0, 0)')
    open(os.path.join(HERE, "feed.fk"), "w").write("\n".join(src + [""] + nets_extra) + "\n")
    return where, benches

VEC = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
def cond(item, n):
    return (("connect_to_logistic_network", "true"), ("logistic_condition", '{"first_signal":{"type":"item","name":"%s"},"comparator":"<","constant":%d}' % (item, n)))

def main():
    import dataclasses
    where, benches = design()
    force(research="all")
    g = read_terrain(os.path.join(ROOT, "keystone", "fields", "middle.ground"))
    g2 = read_terrain(os.path.join(OP, "ground.txt"))
    off = set()
    for gg in (g, g2):
        off |= set(gg.blocking()) | set(gg.cliffs) | {c for v in gg.rocks.values() for c in v}
    stand = read_reading(os.path.join(HERE, "home80.json")).layout
    taken = {tuple(c) for e in stand.entities.values() for c in stand.cells(CAT, e)}
    works = read_layout(os.path.join(HERE, "works.fkp"))
    taken |= {tuple(c) for e in works.entities.values() for c in works.cells(CAT, e)}
    taken -= {(17, 51), (22, 4), (23, 4), (10, -45), (10, -44)}
    d = elaborate(os.path.join(HERE, "feed.fk"))
    for f in d.findings:
        if not f.warning: print("design", f.code, f.where, f.msg[:300])
    t = asks(d)
    base = standing_layout(d)
    mine = {tuple(c) for e in base.entities.values() for c in base.cells(CAT, e)}
    print("own on standing", sorted(mine & taken)[:8], "on blocked", sorted(mine & off)[:8])
    opts = Options(keep_off=frozenset((off | taken) - mine), effort=Scoped(default=Effort(lanes=True, ground=True, tier="transport-belt", inserters=("inserter", "long-handed-inserter", "fast-inserter"))))
    T = time.time()
    r = route(d, base, t, options=opts)
    print("routed in", round(time.time() - T), [x.net for x in r.routes if x.state != "routed"])
    j = judge(d, r.layout, t, routed=r)
    for x in j.findings:
        if not x.warning and x.code == "unrouted": print(x.where, x.msg[:250])
    print(j.verdict.line())
    ents = dict(r.layout.entities)
    held = collections.Counter()
    chest_cells = {k: ents[f"{k}/m/m"] for k in set(where.values()) if f"{k}/m/m" in ents}
    cc = {tuple(int(v) for v in r.layout.xy(e)): 1 for e in chest_cells.values()}
    for rec in r.routes:
        if not rec.net.startswith("x_"): continue
        item = rec.net[2:].replace("_", "-")
        if item not in LIMITS: continue
        for k in rec.keys:
            e = ents.get(k)
            if e is None or "inserter" not in e.name: continue
            x, y = r.layout.xy(e); n = 2 if e.name == "long-handed-inserter" else 1
            vx, vy = VEC[e.piece._d]
            if (round(x - vx * n), round(y - vy * n)) in cc:
                ents[k] = dataclasses.replace(e, attrs=tuple(e.attrs) + cond(item, LIMITS[item])); held[item] += 1
    print("held", dict(held), "not:", [i for i in LIMITS if i not in held])
    lay = dataclasses.replace(r.layout, entities=ents)
    # poles
    cells = {tuple(x) for e in lay.entities.values() for x in lay.cells(CAT, e)}
    reading = read_reading(os.path.join(HERE, "home80.json"))
    lay2, keys, ports = join_standing(lay, reading)
    cells |= {tuple(x) for e in lay2.entities.values() for x in lay2.cells(CAT, e)}
    c = place_poles(lay2, pole="medium-electric-pole", standing=list(keys), keep_off=frozenset(off | taken | cells))
    for f in c.findings:
        if not f.warning: print("poles:", f.code, f.where, f.msg[:200])
    lay2 = merge(lay2, c.layout)
    new = set(lay.entities) | set(c.layout.entities)
    wires = [w for w in lay2.wires if w.a in new or w.b in new]
    partners = {k for w in wires for k in (w.a, w.b)} - new
    wires = [w for w in lay2.wires if w.a in new | partners and w.b in new | partners]
    out = lay2.with_entities(remove=[k for k in lay2.entities if k not in new | partners])
    write_layout(dataclasses.replace(out, wires=tuple(wires)), os.path.join(HERE, "feed.fkp"))
    print("written", dict(collections.Counter(lay2.entities[k].name for k in new)))

main()

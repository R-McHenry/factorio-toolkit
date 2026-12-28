"""The eastern play's additions to the home opening (make_plan.py's `east` mode):
    python3.12 keystone/opening/make_plan.py 100m east   -> east/east.plan
The home tracks are make_plan.py's own; here are the second science block, the extra making it needs and the studies."""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); OP = os.path.dirname(HERE); OUT = os.path.join(HERE, "out")
HOUT = os.path.join(OP, "home", "out")
os.makedirs(OUT, exist_ok=True)
AM = "assembling-machine-1"

# home's limit hands with a higher count (and, for the bench's second turn, the hand on its first assembler)
def lim(name, count, new=None, extra=""):
    s = open(os.path.join(HOUT, name + ".fkp")).read()
    s = re.sub(r'"constant":\d+', '"constant":%d' % count, s)
    open(os.path.join(OUT, (new or name) + ".fkp"), "w").write(s + extra)

lim("lim_u2_belt", 500)
lim("lim_u3_am", 34)
lim("lim_u4_ins", 110)
lim("lim_gear_split", 9)
lim("lim_gear_pole", 100)
HP3 = "e lim_u3_two/hp fast-inserter 25,-8 W\n"
lim("lim_u3_am", 25, "u3_am2", HP3)
lim("lim_u3_lab", 14, "u3_lab2", HP3)
s = open(os.path.join(HOUT, "lim_gear_split.fkp")).read().replace('"splitter"', '"underground-belt"').replace('"constant":4', '"constant":20')
open(os.path.join(OUT, "lim_gear_ug.fkp"), "w").write(s)

U3 = [f"decon {x},{y},{x},{y}" for x, y in ((25, -8), (24, -6), (26, -6), (27, -4))]
def u3(p, q, req, hands):
    return [*U3, "at +15s", f"recipe @27,-8 {AM} {p}", f"recipe @25,-4 {AM} {q}", f"request @24,-8 requester-chest {req}",
            f"paste {hands} @0,0 ghosts"]

UNITS = {"u1": (24, 0), "u2": (24, 8), "u3": (24, -8), "u4": (24, -16), "u5": (24, 16)}

GEAR = [[]]
def cond(item, n):
    return (" connect_to_logistic_network=true logistic_condition='{\"first_signal\":{\"type\":\"item\",\"name\":\"%s\"},"
            "\"comparator\":\"<\",\"constant\":%d}'" % (item, n))

def chest(x, y, req):
    """A requester chest written with what it asks: the old one is taken down first, so nothing lies in it unasked."""
    fs = ",".join('{"comparator":"=","count":%d,"index":%d,"name":"%s","quality":"normal"}' % (n, i + 1, k) for i, (k, n) in enumerate(req.items()))
    return f"requester-chest {x},{y} request_filters='{{\"sections\":[{{\"filters\":[{fs}],\"index\":1}}]}}'"

def fkp(name, rows):
    open(os.path.join(OUT, name + ".fkp"), "w").write("\n".join([f"fkp 3 {name}"] + [f"e {name}/e{i} {r}" for i, r in enumerate(rows)]) + "\n")

njob = [0]
def job(u, p, q, req, qo, po=None, when=None, feed=False):
    if u != "u1": po = None        # only bench u1 has a chest for its first assembler's product
    hp = feed or po is not None
    """A bench job: take the hands, set the recipes, paste the hands with their limits, set the chest's request."""
    njob[0] += 1
    X, Y = UNITS[u]
    name = f"j_{u}_{njob[0]}"
    fast_pq = "inserter" if u == "u4" else "fast-inserter"
    rows = [f"long-handed-inserter {X},{Y+2} N", f"inserter {X+3},{Y+4} W{cond(*qo)}"]
    if hp: rows.insert(0, f"fast-inserter {X+1},{Y} W")
    if po: rows.append(f"inserter {X+5},{Y} W{cond(*po)}")
    if feed: rows.append(f"{fast_pq} {X+2},{Y+2} N")
    rows.append(chest(X, Y, req))
    fkp(name, rows)
    take = [f"decon {x},{y},{x},{y}" for x, y in ((X + 1, Y), (X, Y + 2), (X + 2, Y + 2), (X + 5, Y), (X + 3, Y + 4))]
    return ([f"when {when}"] if when else []) + take + ["at +10s", f"recipe @{X+3},{Y} {AM} {p}", f"recipe @{X+1},{Y+4} {AM} {q}",
            f"paste out/{name}.fkp @0,0 ghosts", "at +2s",
            f"request @{X},{Y} requester-chest " + " ".join(f"{k}={v}" for k, v in req.items())]

def gearjob(recipe, req, limit, when=None):
    njob[0] += 1
    name = f"j_g_{njob[0]}"
    fkp(name, ["inserter -9,30 W", f"inserter -7,28 S{cond(recipe, limit)}", chest(-10, 30, req)])
    return ([f"when {when}"] if when else []) + ["decon -7,28,-7,28", "decon -9,30,-9,30", "at +12s", f"recipe @-7,30 {AM} {recipe}",
            f"paste out/{name}.fkp @0,0 ghosts"]

def labs():
    cells = []
    for f in (os.path.join(HOUT, "scilabs.fkp"), os.path.join(OUT, "sci2.fkp")):
        for line in open(f):
            w = line.split()
            if w[0] == "e" and w[2] == "lab":
                cells.append(w[3])
    return cells

def natures(name):
    return [l for l in open(os.path.join(OUT, name)).read().split("\n") if l]

def q(u, item, n, req, when=None, po=None):
    """One product on a bench's second assembler, to ``n`` in stock; the next job waits for them."""
    return [*job(u, item, item, req, (item, n), when=when), f"when have {item} >= {n}"]

def benches():
    G, I, Cu, C, St, Br = "iron-gear-wheel", "iron-plate", "copper-plate", "electronic-circuit", "steel-plate", "stone-brick"
    pk = "research military-science-pack and have piercing-rounds-magazine >= 20 and have grenade >= 20 and have stone-wall >= 40"
    def packs(u):
        return [*job(u, "military-science-pack", "military-science-pack", {"grenade": 12, "piercing-rounds-magazine": 12, "stone-wall": 24},
                     ("military-science-pack", 160), when=pk), "when have military-science-pack >= 130 or research rocketry"]
    def grenades(u):
        return [*job(u, "grenade", "grenade", {"coal": 120, I: 60}, ("grenade", 80), when="research military-2"), "when have grenade >= 60"]
    fast = "research logistics-2"
    u4 = ["when have inserter >= 105 and have electronic-circuit >= 1400",
          *q("u4", "electric-mining-drill", 90, {G: 100, I: 150, C: 50}),
          *grenades("u4"), *packs("u4"),
          *q("u4", "fast-transport-belt", 310, {G: 200, "transport-belt": 60}, when=fast)]
    u2 = ["when have transport-belt >= 490 and have electronic-circuit >= 1400",
          *q("u2", "gun-turret", 42, {G: 60, I: 120, Cu: 60}),
          *grenades("u2"), *packs("u2"),
          *q("u2", "fast-transport-belt", 310, {G: 200, "transport-belt": 60}, when=fast)]
    u5 = ["when have electronic-circuit >= 1400",
          *q("u5", "inserter", 180, {G: 50, I: 60, C: 60}),
          *job("u5", "stone-wall", "stone-wall", {Br: 200}, ("stone-wall", 180), when="research stone-wall and research military-2"),
          "when have stone-wall >= 120",
          *packs("u5"),
          *job("u5", "inserter", "fast-inserter", {"inserter": 30, I: 60, C: 60}, ("fast-inserter", 68), when="research logistics"),
          "when have fast-inserter >= 66"]
    u1 = ["when have electronic-circuit >= 1400",
          *q("u1", "steam-engine", 26, {G: 100, "pipe": 60, I: 100}),
          *q("u1", "boiler", 13, {"pipe": 55, "stone-furnace": 13}),
          *q("u1", "burner-inserter", 13, {G: 15, I: 15}),
          *q("u1", "splitter", 14, {"transport-belt": 40, I: 50, C: 50}),
          *q("u1", "underground-belt", 24, {"transport-belt": 50, I: 80}),
          *q("u1", "iron-chest", 15, {I: 100}),
          *q("u1", "offshore-pump", 3, {"pipe": 9, G: 6}),
          *job("u1", "piercing-rounds-magazine", "piercing-rounds-magazine", {"firearm-magazine": 40, St: 30, Cu: 60},
               ("piercing-rounds-magazine", 72), when="research military-2"), "when have piercing-rounds-magazine >= 60",
          *packs("u1"),
          *q("u1", "fast-underground-belt", 2, {G: 80, "underground-belt": 6}, when=fast),
          *q("u1", "fast-splitter", 5, {G: 50, C: 50, "splitter": 5}, when=fast)]
    u3 = ["when built sciin and time >= 68m",
          *job("u3", "copper-cable", "medium-electric-pole", {Cu: 100, "iron-stick": 100, St: 60}, ("medium-electric-pole", 82),
               when="research electric-energy-distribution-1", feed=True), "when have medium-electric-pole >= 80",
          *q("u3", "steel-furnace", 52, {St: 120, Br: 200}, when="research advanced-material-processing"),
          *q("u3", "pipe-to-ground", 10, {"pipe": 50, I: 25})]
    carry = (["when have military-science-pack >= 56 and research flammables"] + [f"carry military-science-pack 2 in @{c}" for c in labs()]
             + ["at +60s", "when have military-science-pack >= 56"] + [f"carry military-science-pack 2 in @{c}" for c in labs()]
             + ["at +60s", "when have military-science-pack >= 8"] + [f"carry military-science-pack 1 in @{c}" for c in labs()[:12]])
    return [*(t + ["game --file drills.lua"] for t in (u1, u2, u3, u4, u5)), carry]

def works():
    """The iron works (gen_works.py), off the science's column."""
    return [["when built sciin and have assembling-machine-1 >= 8 and have inserter >= 24 and have transport-belt >= 95 and have splitter >= 1 "
             "and have small-electric-pole >= 16 and have storage-chest >= 3",
             "decon 22,25,22,25", "at +10s", "works: paste out/works.fkp @0,0 ghosts"],
            ["when research electric-energy-distribution-1 and built works", "recipe @34,40 assembling-machine-1 iron-stick"],
            ["on drills repeat 5m when time >= 60m do game --file drills.lua"]]

ROCKET_AT = [(39, 11), (43, 11), (47, 11), (39, 17), (43, 17), (47, 17)]
def oil():
    make = [*gearjob("pipe-to-ground", {"iron-plate": 25, "pipe": 50}, 8, when="have underground-belt >= 16 and have pipe >= 150"),
            *gearjob("pumpjack", {"steel-plate": 5, "iron-gear-wheel": 10, "electronic-circuit": 5, "pipe": 10}, 1, when="research oil-gathering"),
            *gearjob("oil-refinery", {"steel-plate": 15, "iron-gear-wheel": 10, "electronic-circuit": 10, "pipe": 10, "stone-brick": 10}, 1, when="research oil-processing"),
            *gearjob("chemical-plant", {"steel-plate": 10, "iron-gear-wheel": 10, "electronic-circuit": 10, "pipe": 10}, 2, when="made oil-refinery >= 1")]
    stageA = ["when have pumpjack >= 1 and have pipe-to-ground >= 8",
              "decon 57,-11,57,-11", "decon 58,-11,58,-11", "decon 22,-19,22,-19", *natures("oil.nature"), "at +20s",
              "oil_a: paste out/oil_a.fkp @0,0 ghosts"]
    stageB = ["when research oil-processing and have oil-refinery >= 1 and built oil_a", "paste out/oil_ref.fkp @0,0 ghosts"]
    stageC = ["when research sulfur-processing and have chemical-plant >= 1", "paste out/oil_su.fkp @0,0 ghosts"]
    stageD = ["when research explosives and have chemical-plant >= 1", "paste out/oil_ex.fkp @0,0 ghosts"]

    GEAR[0][:] = make
    rockets = ["when research rocketry"] + [f"recipe @{x},{y} {AM} rocket" for x, y in ROCKET_AT]
    return [stageA, stageB, stageC, stageD, rockets]

SP = "game --file spider.lua"
def go(*p):
    return [f"{SP} go " + " ".join(f"{x},{y}" for x, y in p), "at +3s", "when arrived kit-spider"]

# rockets/gen.py's stands, 29 off every worm; `stay` at each until nothing lives there
NESTS = [("n5", [], [(482, -12)]), ("n4", [(468, -100)], [(486, -213)]), ("n3", [], [(450, -266)]),
         ("n2", [(440, -230), (300, -215), (200, -215)], [(200, -241)]), ("n1", [(150, -250), (130, -335)], [(71, -277)])]
def spider():
    out = ["when research rocketry", f"{SP} requests clear trash=no rocket=200", "when made rocket >= 195", "at +20s", "decon 49,22,49,22"]
    for n, via, stands in NESTS:
        if via: out += go(*via)
        for s in stands:
            out += go(s) + ["at +45s"]
        out += [f"game --file nests.lua"]
    out += go((150, -250), (300, -215), (440, -230), (468, -100), (14, 4)) + ["game --file nests.lua"]
    return [out]

def coal():
    """Coal off the electric drills' bus into an active provider (the steel column's, idle since its hands were cut)."""
    fkp("coalbus", ["small-electric-pole 41,55", "inserter 41,54 E" + cond("coal", 700), "active-provider-chest 40,54"])
    return ["when time >= 45m", "decon 33,55,33,55", "decon 33,56,33,56", "when have active-provider-chest >= 1 or time >= 50m", "paste out/coalbus.fkp @0,0 ghosts", "at +40s", "wire @41,55 small-electric-pole @46,57 medium-electric-pole copper"]

def lanes():
    """With the steel columns cut, trunk A (three rows) only fills chests. It is turned into trunk B's north lane: the
    science's column then carries both lanes of a belt."""
    fkp("lane", ["transport-belt 17,48 S"])
    return ["when research advanced-material-processing", "decon 17,48,17,48", "decon 17,50,17,50", "at +15s", "paste out/lane.fkp @0,0 ghosts"]

# ---- step 4: the arm east. arm/plan_arm.py's bench jobs, moved ARM_LATE minutes on (the benches are the
# military's until minute 85), and a spider tour of its first round only: one steam row, the coal, one furnace row,
# its mines and the guards; the second steam part is left out.
ARM_LATE = 37
def late(line):
    def f(m):
        t = int(m.group(1)) * 60 + int(m.group(2)[:-1] if m.group(2) else 0) + ARM_LATE * 60
        return "time >= %dm" % (t // 60) + ("%ds" % (t % 60) if t % 60 else "")
    line = re.sub(r"time >= (\d+)m(\d+s)?", f, line)
    return line.replace("paste arm/out/", "paste ../arm/out/").replace("game --file arm/", "game --file ../arm/")

ARM_BILL = ("boiler=13 burner-inserter=13 coal=30 construction-robot=20 electric-mining-drill=88 fast-inserter=62 fast-splitter=5 "
            "fast-transport-belt=307 fast-underground-belt=2 firearm-magazine=400 gun-turret=18 inserter=48 iron-chest=14 "
            "medium-electric-pole=79 offshore-pump=3 pipe=22 pipe-to-ground=8 small-electric-pole=12 splitter=4 steam-engine=26 "
            "steel-furnace=48 transport-belt=416 underground-belt=10")

def arm():
    sys.path.insert(0, os.path.join(OP, "arm"))
    import plan_arm, st_gen
    t = plan_arm.tracks()
    benches = [[late(l) for l in tr] for tr in (*t[:6], t[7], *t[11:])]
    stations = st_gen.stations
    nature_at = st_gen.NATURE
    tour = []
    def visit(i, wait):
        part, sx, sy, got = stations[i]
        # where the spider sticks going straight, it goes round: from station 4 and from the mines' far end
        way = {5: [(344, -188), (sx, sy)], 27: [(532, -87), (500, -90), (sx, sy)]}.get(i, [(sx, sy)])
        out = go(*way) + ["decon %d,%d,%d,%d" % (x, y, x, y) for x, y in nature_at[i]]
        if nature_at[i]: out.append("at +8s")
        return out + [f"paste ../arm/out/st{i}.fkp @0,0 ghosts", f"at +{wait}s"]
    ids = [i for i, st in enumerate(stations) if st[0] != "plantB" and i not in (23, 24, 25, 26)]     # the far guards faced nests now gone
    for i in ids: tour += visit(i, 25)
    back = ((500, -84), (446, -84), (14, 4))
    tour += go(*back) + [f"{SP} requests clear trash=no " + ARM_BILL, "at +60s"]
    for i in ids: tour += visit(i, 10)
    tour += go(*back) + ["game --file nests.lua"]
    robots = [f"carry construction-robot 4 out @{p}" for p in ("8,8", "14,38", "33,-9", "43,32", "-36,20", "-44,66")]
    spider = ["when time >= 101m", "decon 49,22,49,22", "when arrived kit-spider", *robots, "at +20s", f"{SP} requests clear trash=no " + ARM_BILL,
              "when time >= 110m", *tour]
    guard = ["when time >= 105m and have gun-turret >= 24 and have firearm-magazine >= 480", "paste out/guard_north.fkp @0,0 ghosts"]
    return [*benches, spider, guard]

def tracks_more():
    return [*benches(), *works(), *oil(), *spider(), coal(), lanes()]

def tracks_old():
    return [*military(), *oil(), *spider(), coal(), lanes(), *arm()]

def tracks():
    mall2 = ["when built sciin and have electronic-circuit >= 800",
             *u3("iron-gear-wheel", AM, "iron-plate=60 electronic-circuit=24", "out/u3_am2.fkp"),
             "when have assembling-machine-1 >= 23",
             *u3("iron-gear-wheel", "lab", "iron-plate=60 electronic-circuit=40 transport-belt=16", "out/u3_lab2.fkp"),
             "when have lab >= 14",
             *u3("copper-cable", "electronic-circuit", "copper-plate=60 iron-plate=40", "../home/out/lim_u3_circ.fkp")]
    ug = ["when research fast-inserter and have small-electric-pole >= 90 and have splitter >= 4",
          "decon -7,28,-7,28", "decon -9,30,-9,30", "at +8s", f"recipe @-7,30 {AM} underground-belt",
          "request @-10,30 requester-chest iron-plate=40 transport-belt=40", "at +2s", "paste out/lim_gear_ug.fkp @0,0 ghosts"]
    sci2 = ["when built sciin and have assembling-machine-1 >= 17 and have lab >= 14 and have inserter >= 46 and have splitter >= 4 "
            "and have small-electric-pole >= 36 and have transport-belt >= 290 and have underground-belt >= 10",
            "decon 22,-28,22,-28", "decon -2,-22,-2,-22", *[l for l in open(os.path.join(OUT, "sci2.nature")).read().split("\n") if l], "at +15s",
            "sci2: paste out/sci2.fkp @0,0 ghosts"]
    more = tracks_more()
    return (mall2, ug + GEAR[0], sci2, *more)

# studies done, nothing more goes to the science: its belt is cut, above the second block's tap
AFTER = ["when research rocketry", "decon 22,-21,22,-21"]

Q1 = ("steel-processing gun-turret logistics logistic-science-pack fast-inserter advanced-material-processing "
      "electric-energy-distribution-1 military military-2 stone-wall engine automation-2 fluid-handling oil-gathering military-science-pack")
Q2 = "sulfur-processing explosives flammables rocketry logistics-2"

def mended(m):
    """The thinner sinks. (The home parts' trash flag is left as it is played: set where the game reads it, the flag
    takes the early benches' stock away and nothing is built.)"""
    name = m.group(1)
    if name in ("sinkA", "sinkF"):
        return f"paste out/{name}.fkp"
    return m.group(0)

def finish(out):
    res = []
    # the coal pit must not die: it feeds itself or nothing does (more coal in, and coal out of the steel furnaces)
    res_extra = ["on rescue repeat 2m when time >= 40m and have coal < 3 do " + f"carry coal 5 out @{x},{y} --inventory fuel"
                 for x, y in ((11, 60), (21, 60), (31, 60))]
    res_extra = [r.replace("on rescue", f"on rescue{i}") for i, r in enumerate(res_extra)]
    for l in out:
        if l == "from start":
            res.append(l); res.extend(res_extra); continue
        if l.startswith("on queue "):
            res.append(f"on queue repeat 30s when research electric-mining-drill and alert no-research do research {Q1}")
            res.append(f"on queue2 repeat 30s when research oil-processing and alert no-research do research {Q2}")
            continue
        for n in ("grid", "power"):
            l = l.replace(f"home/out/{n}.fkp", f"@@/{n}.fkp")
        for n in ("lim_u2_belt", "lim_u4_ins", "lim_gear_split", "lim_gear_pole", "lim_u3_am"):
            l = l.replace(f"home/out/{n}.fkp", f"@@/{n}.fkp")
        l = re.sub(r"when have splitter >= 3$", "when have splitter >= 8", l, flags=re.M)
        l = l.replace("paste home/out/sciin.fkp", "sciin: paste home/out/sciin.fkp")
        l = l.replace("paste home/out/", "paste ../home/out/").replace("game --file smoke.lua", "game --file ../smoke.lua").replace("@@/", "out/")
        l = re.sub(r"when have assembling-machine-1 >= 20$", "when have assembling-machine-1 >= 28", l, flags=re.M)     # the works' eight
        res.append(re.sub(r"paste \.\./home/out/(\w+)\.fkp", mended, l))
    return res

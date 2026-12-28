"""Writes the caught nest: keystone/blocks/ents/nest.ent and its copper wires ents/nest.wires.
python3.12 keystone/bench/nest_gen.py     The geometry is described at the head of blocks/nest.fk."""
import json, os
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
L, used = [], {}

def cells_of(x, y, w, h):
    return [(x - w // 2 + i, y - h // 2 + j) for i in range(w) for j in range(h)]

def put(name, x, y, rest="", size=(1, 1), label=None, cells=None):
    for c in cells or cells_of(x, y, *size):
        assert c not in used, (c, used[c], name, x, y)
        used[c] = name
    L.append(f"{label + ': ' if label else ''}{name} {x},{y} {rest}".rstrip())

def q(d):
    return "'" + json.dumps(d, separators=(",", ":")) + "'"

def request(item, n):
    return "request_filters=" + q({"sections": [{"index": 1, "filters": [
        {"index": 1, "name": item, "quality": "normal", "comparator": "=", "count": n}]}]})

def stock(inv, item, n):    # item requests: robots put these in once, when the ghost is built
    return "items=" + q([{"id": {"name": item}, "items": {"in_inventory": [{"inventory": inv, "stack": 0, "count": n}]}}])

def cond(a, cmp, b=None, const=None):
    c = {"first_signal": a, "comparator": cmp}
    if b: c["second_signal"] = b
    else: c["constant"] = const
    return "control_behavior=" + q({"circuit_enabled": True, "circuit_condition": c})

V = lambda n: {"type": "virtual", "name": n}
I = lambda n: {"type": "item", "name": n}

# the nest stands here (robots never place it): cells 6..10 x 6..10
for c in cells_of(8, 8, 5, 5): used[c] = "nest"

# feed: bioflux chest, a burner hand into the nest, a second burner hand that gives it coal
put("requester-chest", 12, 8, request("bioflux", 20), label="flux")
put("burner-inserter", 11, 8, "E " + stock(1, "coal", 5), label="feed")
put("burner-inserter", 11, 9, "S " + stock(1, "coal", 5), label="stoke")
put("requester-chest", 11, 10, request("coal", 10), label="coal1")
# eggs: a hand out of the nest into a provider chest (only while it holds fewer than the wanted number), a burner hand
# out of the chest into the fire (whenever nothing is wanted, and 3 minutes in every 20)
put("inserter", 11, 7, "W " + cond(I("biter-egg"), "<", b=V("signal-W")), label="egghand")
put("passive-provider-chest", 12, 7, label="eggs")
put("burner-inserter", 13, 7, "W " + stock(1, "coal", 5) + " " + cond(V("signal-K"), "<", const=1), label="dump")
put("burner-inserter", 13, 6, "N " + stock(1, "coal", 5), label="stoke2")
put("requester-chest", 13, 5, request("coal", 10), label="coal2")
# spoilage: out of the flux chest and out of the nest's own spent-fuel slot, into the same fire
put("inserter", 13, 8, "W filter=spoilage", label="rotc")
put("long-handed-inserter", 12, 9, "W filter=spoilage", label="rotn")
put("heating-tower", 15, 8, size=(3, 3), label="tower")
# the keeper of the nest: a rocket turret with capture rockets takes it back if it ever goes wild
# (a rocket turret does not fire at anything nearer than 15 tiles: it stands 17 south of the nest)
put("rocket-turret", 8, 25, stock(1, "capture-robot-rocket", 1) + " control_behavior=" + q({"read_ammo": True}), size=(3, 3), label="keeper")
put("inserter", 10, 25, "E " + cond(V("signal-R"), ">", const=0), label="khand")
# a rocket goes to the keeper only while there is bioflux to feed what it catches, one at a time
put("decider-combinator", 13, 22, "N decider_conditions=" + q({"conditions": [{"first_signal": I("bioflux"), "comparator": ">", "constant": 0},
    {"first_signal": I("capture-robot-rocket"), "comparator": "<", "constant": 1, "compare_type": "and"}],
    "outputs": [{"signal": V("signal-R"), "copy_count_from_input": False}]}), cells=[(13, 21), (13, 22)], label="kgate")
put("requester-chest", 11, 25, request("capture-robot-rocket", 1), label="kchest")
# wanted eggs (signal W, set by hand), and the clock that empties the chest
put("constant-combinator", 12, 4, "sections=" + q({"sections": [{"index": 1, "filters": [
    {"index": 1, "type": "virtual", "name": "signal-W", "quality": "normal", "comparator": "=", "count": 0}]}]}), label="want")
put("constant-combinator", 13, 3, "sections=" + q({"sections": [{"index": 1, "filters": [
    {"index": 1, "type": "virtual", "name": "signal-T", "quality": "normal", "comparator": "=", "count": 1}]}]}), label="one")
put("decider-combinator", 14, 4, "N decider_conditions=" + q({"conditions": [{"first_signal": V("signal-T"), "comparator": "<", "constant": 72000}],
    "outputs": [{"signal": V("signal-T")}]}), cells=[(14, 3), (14, 4)], label="clock")
put("decider-combinator", 15, 4, "N decider_conditions=" + q({"conditions": [{"first_signal": V("signal-T"), "comparator": ">", "constant": 10800},
    {"first_signal": V("signal-W"), "comparator": ">", "constant": 0, "compare_type": "and"}],
    "outputs": [{"signal": V("signal-K"), "copy_count_from_input": False}]}), cells=[(15, 3), (15, 4)], label="keep")
core = list(L)
# guns at the four corners, each with a hand and a chest of rounds, and 20 rounds put in when built. A second file:
# a wild nest is an ordinary target and the guns would kill it, so they are pasted only when it is caught.
L.clear()
R = "piercing-rounds-magazine"
for nm, tx, ty, hy, cy, d, hx in (("nw", 2, 2, 3, 4, "S", 1), ("ne", 18, 2, 3, 4, "S", 17), ("sw", 2, 15, 13, 12, "N", 1), ("se", 18, 15, 13, 12, "N", 17)):
    put("gun-turret", tx, ty, stock(1, R, 20), size=(2, 2), label="g" + nm)
    put("inserter", hx, hy, d, label="h" + nm)
    put("requester-chest", hx, cy, request(R, 20), label="c" + nm)
guns = list(L); L[:] = core
put("roboport", 9, 2, size=(4, 4), label="port")
POLES = {"p1": (3, 3), "p2": (6, 5), "p3": (12, 6), "p4": (15, 2), "p5": (3, 11), "p6": (12, 12), "p7": (15, 12), "p8": (7, 12), "p9": (12, 17), "p10": (12, 22)}
for k, (x, y) in POLES.items():
    put("medium-electric-pole", x, y, label=k)
open(os.path.join(K, "blocks", "ents", "nest_guns.ent"), "w").write("# written by bench/nest_gen.py: the nest's guns\n" + "\n".join(guns) + "\n")
open(os.path.join(K, "blocks", "ents", "nest.ent"), "w").write("# written by bench/nest_gen.py: the caught nest\n" + "\n".join(L) + "\n")

# circuit wires go in the design (blocks/nest.fk); copper wires here
def near(a, b): return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 <= 81
pairs = [("p1", "p2"), ("p2", "p3"), ("p3", "p4"), ("p1", "p5"), ("p5", "p8"), ("p8", "p6"), ("p6", "p7"), ("p3", "p6"), ("p6", "p9"), ("p9", "p10")]
for a, b in pairs: assert near(POLES[a], POLES[b]), (a, b)
open(os.path.join(K, "blocks", "ents", "nest.wires"), "w").write("".join(f"{a} {b}\n" for a, b in pairs))
print(len(L), "+", len(guns), "pieces")

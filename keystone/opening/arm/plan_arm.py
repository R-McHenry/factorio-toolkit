"""The arm's part of the opening, for make_plan.py's `arm` mode: the benches turn the stock into the first piece's
pieces from minute 50 while the stock still grows. Writes arm/out/h_*.fkp (a bench's hands, with their limits)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")
UNITS = {"u1": (24, 0), "u2": (24, 8), "u3": (24, -8), "u4": (24, -16), "u5": (24, 16)}
AM = "assembling-machine-1"

def cond(item, n):
    return (" connect_to_logistic_network=true logistic_condition='{\"first_signal\":{\"type\":\"item\",\"name\":\"%s\"},"
            "\"comparator\":\"<\",\"constant\":%d}'" % (item, n))
def fkp(name, rows):
    os.makedirs(OUT, exist_ok=True)
    out = [f"fkp 3 {name}"] + [f"e {name}/e{i} {r}" for i, r in enumerate(rows)]
    open(os.path.join(OUT, name + ".fkp"), "w").write("\n".join(out) + "\n")

def hands(u, pq_n, qo, po):
    X, Y = UNITS[u]
    fast_pq = "inserter" if u == "u4" else "fast-inserter"
    rows = [f"fast-inserter {X+1},{Y} W", f"long-handed-inserter {X},{Y+2} N",
            f"inserter {X+3},{Y+4} W{cond(*qo)}"]
    if po:
        rows.append(f"inserter {X+5},{Y} W{cond(*po)}")
    if pq_n:
        rows.append(f"{fast_pq} {X+2},{Y+2} N")
    return rows

def take(u):
    X, Y = UNITS[u]
    return [f"decon {x},{y},{x},{y}" for x, y in ((X + 1, Y), (X, Y + 2), (X + 2, Y + 2), (X + 5, Y), (X + 3, Y + 4))]

n = [0]
def job(u, p, q, req, qo, po=None, when=None, feed=True):
    """when: what is waited for first; p: the first assembler's recipe; q: the second's; req: the chest's request;
    qo=(item, limit); po=(item, limit) where the first's product goes to stock; feed: the first's product goes to the second."""
    n[0] += 1
    X, Y = UNITS[u]
    name = f"h_{u}_{n[0]}"
    fkp(name, hands(u, feed, qo, po))
    out = [f"when {when}"] if when else []
    out += take(u) + ["at +10s", f"recipe @{X+3},{Y} {AM} {p}", f"recipe @{X+1},{Y+4} {AM} {q}",
                      f"paste arm/out/{name}.fkp @0,0 ghosts", "at +8s",
                      f"request @{X},{Y} requester-chest " + " ".join(f"{k}={v}" for k, v in req.items())]
    return out

def prep(u, when):
    """The bench's requester without a bar, and its belt hand held to 150 plates, long before the bench is wanted."""
    X, Y = UNITS[u]
    kind = "fast-inserter" if u in ("u2", "u3") else "inserter"
    fkp(f"feed_{u}", [f"requester-chest {X},{Y} trash_not_requested=true",
        f"{kind} 23,{Y} W circuit_enabled=true circuit_condition=" + "'{\"first_signal\":{\"type\":\"item\",\"name\":\"iron-plate\"},\"comparator\":\"<\",\"constant\":20}'"])
    return [f"when {when}", f"paste arm/out/feed_{u}.fkp @0,0 ghosts", "at +5s", f"wire @23,{Y} {kind} @{X},{Y} requester-chest green"]

def gearjob(recipe, req, lim, when=None, fast=False):
    n[0] += 1
    name = f"h_g_{n[0]}"
    fkp(name, [f"{'fast-inserter' if fast else 'inserter'} -9,30 W", f"inserter -7,28 S{cond(recipe, lim)}"])
    return ([f"when {when}"] if when else []) + ["decon -7,28,-7,28", "decon -9,30,-9,30", "at +10s", f"recipe @-7,30 {AM} {recipe}",
            "request @-10,30 requester-chest " + " ".join(f"{k}={v}" for k, v in req.items()), f"paste arm/out/{name}.fkp @0,0 ghosts"]

GEAR = "iron-gear-wheel"
def tracks():
    T = "built-never"
    u1 = [*job("u1", "firearm-magazine", "firearm-magazine", {"iron-plate": 200}, ("firearm-magazine", 700), po=("firearm-magazine", 700), when="time >= 50m", feed=False),
          *job("u1", "pipe", "boiler", {"iron-plate": 60, "pipe": 50, "stone-furnace": 40}, ("boiler", 44), po=("pipe", 900), when="time >= 62m", feed=False),
          *job("u1", GEAR, "burner-inserter", {"iron-plate": 100}, ("burner-inserter", 45), when="time >= 65m"),
          *job("u1", GEAR, "splitter", {"iron-plate": 60, "electronic-circuit": 40, "transport-belt": 40}, ("splitter", 24), when="time >= 66m30s"),
          *job("u1", GEAR, "fast-splitter", {"iron-plate": 40, "electronic-circuit": 60, "splitter": 5}, ("fast-splitter", 8), when="time >= 69m"),
          *job("u1", GEAR, "inserter", {"iron-plate": 100, "electronic-circuit": 60}, ("inserter", 130), when="time >= 71m"),
          *job("u1", GEAR, "fast-inserter", {"iron-plate": 80, "electronic-circuit": 100, "inserter": 24}, ("fast-inserter", 68), po=("iron-gear-wheel", 600), when="time >= 74m30s", feed=False),
          *job("u1", GEAR, "inserter", {"iron-plate": 100, "electronic-circuit": 60}, ("inserter", 60), when="time >= 81m")]
    u2 = [*job("u2", GEAR, "gun-turret", {"iron-plate": 200, "copper-plate": 80}, ("gun-turret", 42), when="time >= 50m"),
          *job("u2", GEAR, "fast-underground-belt", {"iron-plate": 100, "underground-belt": 2}, ("fast-underground-belt", 2), when="time >= 66m"),
          *job("u2", GEAR, "fast-transport-belt", {"iron-plate": 100, "transport-belt": 100, "iron-gear-wheel": 100}, ("fast-transport-belt", 320), when="time >= 67m30s"),
          *job("u2", GEAR, "iron-chest", {"iron-plate": 100}, ("iron-chest", 18), when="time >= 78m", feed=False),
          *job("u2", GEAR, "underground-belt", {"iron-plate": 100, "transport-belt": 60}, ("underground-belt", 16), when="time >= 80m"),
          *job("u2", GEAR, "pipe-to-ground", {"iron-plate": 100, "pipe": 60}, ("pipe-to-ground", 10), when="time >= 82m30s", feed=False),
          *job("u2", GEAR, "electric-mining-drill", {"iron-plate": 200, "electronic-circuit": 60}, ("electric-mining-drill", 122), when="time >= 83m")]
    u3 = [*job("u3", GEAR, "steam-engine", {"iron-plate": 200, "pipe": 100}, ("steam-engine", 34), when="time >= 62m30s"),
          *job("u3", "iron-stick", "medium-electric-pole", {"iron-plate": 100, "steel-plate": 60, "copper-cable": 60}, ("medium-electric-pole", 100), when="research electric-energy-distribution-1 and time >= 68m30s"),
          *job("u3", GEAR, "steel-furnace", {"iron-plate": 60, "steel-plate": 80, "stone-brick": 100}, ("steel-furnace", 50), when="research advanced-material-processing and time >= 77m30s", feed=False),
          *job("u3", GEAR, "steam-engine", {"iron-plate": 200, "pipe": 100}, ("steam-engine", 88), when="time >= 82m")]
    u4 = [*job("u4", GEAR, "transport-belt", {"iron-plate": 200}, ("transport-belt", 1000), when="time >= 50m"),
          *job("u4", GEAR, "electric-mining-drill", {"iron-plate": 200, "electronic-circuit": 60}, ("electric-mining-drill", 90), when="time >= 66m"),
          *job("u4", GEAR, "steel-furnace", {"iron-plate": 60, "steel-plate": 80, "stone-brick": 100}, ("steel-furnace", 50), when="research advanced-material-processing and time >= 72m30s", feed=False),
          *job("u4", GEAR, "transport-belt", {"iron-plate": 200}, ("transport-belt", 650), when="time >= 77m30s")]
    u5 = [*job("u5", GEAR, "electric-mining-drill", {"iron-plate": 200, "electronic-circuit": 60}, ("electric-mining-drill", 90), when="time >= 60m"),
          *job("u5", GEAR, "fast-transport-belt", {"iron-plate": 100, "transport-belt": 100, "iron-gear-wheel": 100}, ("fast-transport-belt", 310), when="research logistics-2 and time >= 64m"),
          *job("u5", GEAR, "transport-belt", {"iron-plate": 200}, ("transport-belt", 650), when="time >= 82m30s")]
    g = [*gearjob("pipe", {"iron-plate": 100}, 900, when="time >= 52m"),
         *gearjob("stone-furnace", {"stone": 150}, 48, when="time >= 59m"),
         *gearjob("pipe-to-ground", {"iron-plate": 60, "pipe": 60}, 10, when="time >= 63m", fast=False),
         *gearjob("pipe", {"iron-plate": 100}, 600, when="time >= 65m30s"),
         *gearjob("copper-cable", {"copper-plate": 200}, 600, when="time >= 68m", fast=True),
         *gearjob("steel-furnace", {"steel-plate": 80, "stone-brick": 100}, 50, when="research advanced-material-processing and time >= 72m30s", fast=True),
         *gearjob("pipe", {"iron-plate": 100}, 400, when="time >= 81m")]
    preps = [prep(u, f"time >= {t}m") for u, t in (("u1", 49), ("u2", 49), ("u4", 49), ("u3", 62), ("u5", 59))]
    fkp("chest_g", ["requester-chest -10,30 trash_not_requested=true"])
    preps.append(["when time >= 51m", "paste arm/out/chest_g.fkp @0,0 ghosts"])
    wires = ["when time >= 94m",'wire @457,-92 medium-electric-pole @465,-92 medium-electric-pole copper','wire @465,-92 medium-electric-pole @465,-84 medium-electric-pole copper','wire @465,-92 medium-electric-pole @471,-92 medium-electric-pole copper','wire @465,-84 medium-electric-pole @471,-84 medium-electric-pole copper','wire @471,-92 medium-electric-pole @477,-92 medium-electric-pole copper','wire @471,-84 medium-electric-pole @477,-84 medium-electric-pole copper','wire @477,-92 medium-electric-pole @483,-92 medium-electric-pole copper','wire @477,-84 medium-electric-pole @483,-84 medium-electric-pole copper','wire @483,-92 medium-electric-pole @489,-92 medium-electric-pole copper','wire @483,-84 medium-electric-pole @489,-84 medium-electric-pole copper','wire @489,-92 medium-electric-pole @495,-92 medium-electric-pole copper','wire @489,-84 medium-electric-pole @495,-84 medium-electric-pole copper','wire @495,-92 medium-electric-pole @501,-92 medium-electric-pole copper','wire @495,-84 medium-electric-pole @501,-84 medium-electric-pole copper','wire @501,-92 medium-electric-pole @507,-92 medium-electric-pole copper','wire @501,-84 medium-electric-pole @507,-84 medium-electric-pole copper']
    saves = ["when time >= 96m", "save e96"]
    import sp_plan
    return (u1, u2, u3, u4, u5, g, saves, wires, sp_plan.track(), ["on mon repeat 4s when time >= 62m do game --file arm/spmon.lua"], ["on st repeat 30s when time >= 76m do game --file arm/stat.lua"], *preps)

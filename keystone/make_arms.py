"""Military packs for the worm of Vulcanus (and the ring's guns): arms.plan, from R1's save, beside M3. Grenades where coal and iron run on one belt, walls at the brick belt, both carried to a bench at the blue packs' belt, whose other lane is empty until white packs come.
1,300 crafts, 2,600 packs: bullet damage 3, 4 and 5 (1,200), firing speed 3 and 4 (700), rockets for Gleba (120), firing speed 5 (500) (lab/worm.sh and worm2.sh say why those)."""
from collections import Counter
from base import *
N, LOTS = 1300, 13
def fkp(name, ents, wires=()):
    own(name, ents, wires); lay = read_layout(os.path.join(OUT, name + ".fkp")); n = Counter(tuple(c) for e in lay.entities.values() for c in lay.cells(CAT, e)); bad = [c for c, k in n.items() if k > 1]; assert not bad, f"{name}: two pieces on {bad[:4]}"
def own(name, ents, wires=()): open(os.path.join(OUT, name + ".fkp"), "w").write(f"fkp 3 {name}\n" + "".join(f"e {l}\n" for l in ents) + "".join(f"w 0 copper {w}\n" for w in wires))
gren = [f"{k}{i} {l}" for i, x in enumerate((-23, -17)) for k, l in (("m", f"assembling-machine-2 {x},88 recipe=grenade"), ("h", f"fast-inserter {x},86 N"), ("o", f"inserter {x},90 N"), ("c", f"passive-provider-chest {x},91"))]
fkp("arms_grenades", gren + ["p medium-electric-pole -20,87", "s medium-electric-pole -18,82"], ["s p"])      # s, and t below: standing poles, for the wire
fkp("arms_walls", ["m assembling-machine-2 81,-11 recipe=stone-wall", "h fast-inserter 81,-9 S", "o inserter 81,-13 S", "c passive-provider-chest 81,-14"])
# bricks were the slow part: two drills into one furnace where the brick row's coal branch ends; a long hand puts the bricks over the coal onto the brick belt
fkp("arms_bricks", ["a electric-mining-drill 67,-12 E", "b electric-mining-drill 72,-12 W", "f steel-furnace 70,-11", "c inserter 69,-10 S", "l long-handed-inserter 70,-10 N use_filters=true filters='[{\"index\":1,\"name\":\"stone-brick\",\"quality\":\"normal\",\"comparator\":\"=\"}]'", "p medium-electric-pole 71,-10", "q medium-electric-pole 74,-11"] + [f"t{x} transport-belt {x},-9 E" for x in (67, 68, 69)], ["p q"])
packs = ["a assembling-machine-2 42,128 recipe=military-science-pack", "r assembling-machine-2 42,124 recipe=piercing-rounds-magazine", "b assembling-machine-2 42,120 recipe=military-science-pack", "ra inserter 42,126 N", "rb inserter 42,122 S", "oa inserter 44,128 W", "ob inserter 44,120 W", "p medium-electric-pole 40,126", "q medium-electric-pole 40,122", "t medium-electric-pole 44,130"]
IN = {"a": (127, 128), "r": (123, 124, 125), "b": (120, 121)}
packs += [f"{k}h{i} inserter 40,{y} W" for k, ys in IN.items() for i, y in enumerate(ys)] + [f"{k}c{i} steel-chest 39,{y}" for k, ys in IN.items() for i, y in enumerate(ys)]
fkp("arms_packs", packs, ["p q", "p t"])
def carry(item, n, y): return f"  carry {item} {n} in @39,{y} --name steel-chest"
L = ["# Military packs beside M3 (written by make_arms.py)", "from r1", "b: paste out/arms_bricks.fkp @0,0 ghosts", "game --file ../spine/lua/first.lua stone-wall military-2 military-science-pack      # the queue is full by now: to its front",
     "[ when research military-science-pack and have passive-provider-chest >= 3 and have steel-chest >= 7      # out of stock, not from under the bench that makes them", "  g: paste out/arms_grenades.fkp @0,0 ghosts", "  w: paste out/arms_walls.fkp @0,0 ghosts", "  k: paste out/arms_packs.fkp @0,0 ghosts", "]"]
half = N // 2
L += ["[ when built k      # the rounds: magazines, steel and copper in four lots"]
for i in range(4): L += [f"  when have firearm-magazine >= {half + 200} and have steel-plate >= {half // 4}", carry("firearm-magazine", half // 2, 123), carry("steel-plate", half // 4, 124), f"  when have copper-plate >= {half // 2}", carry("copper-plate", half // 2, 125), "  at +15m"]
L = L[:-1] + ["]", "[ when built g and built w and built k"]
lot = half // LOTS
for i in range(LOTS): L += [f"  when have grenade >= {2 * lot} and have stone-wall >= {4 * lot}"] + [c for ys in ((127, 128), (120, 121)) for c in (carry("grenade", lot, ys[0]), carry("stone-wall", 2 * lot, ys[1]))] + ["  at +1m"]
L = L[:-1] + ["]", f"[ when made grenade >= {N}", "  decon -23,86,-23,86", "  decon -17,86,-17,86", "]", f"[ when made stone-wall >= {2 * N}", "  decon 81,-9,81,-9", "]",
     "[ when made military-science-pack >= 200      # these two want no blue pack, and the ring needs them", "  game --file ../spine/lua/first.lua physical-projectile-damage-3 weapon-shooting-speed-3 weapon-shooting-speed-4", "]",
     f"[ when made military-science-pack >= {2 * N}", "  save arms", "]", "[ when research physical-projectile-damage-5 and research weapon-shooting-speed-4", "  save arms5", "]",
     "on harm repeat 10m when made military-science-pack >= 200 and research rocket-silo do game --file ../spine/lua/first.lua physical-projectile-damage-4 physical-projectile-damage-5      # again and again: the queue holds seven, and once, pushed off its end, this one never came back: the pad waited for it, and all white packs for the pad", "on keep repeat 1m when alert no-research do research research-speed-3 low-density-structure processing-unit", "end +300m", ""]
open(os.path.join(HERE, "arms.plan"), "w").write("\n".join(L))

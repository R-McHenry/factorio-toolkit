"""Waits on goods the benches themselves make: `when have ITEM >= N` where the orders before it, in the same block, made fewer of ITEM than what the block has carried off plus N. Such a wait hangs for good unless something else makes ITEM.
python3.12 keystone/lab/haves.py [PLAN]"""
import os, re, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [H, os.path.join(H, "..")]
import make_m6, make_m7
R = dict(make_m6.R); R.update(make_m7.R); OUT = {"copper-cable": 2, "iron-stick": 2, "pipe": 1, "concrete": 10, "refined-concrete": 10}
YIELD = {"copper-cable": ("copper-plate", 2), "iron-stick": ("iron-plate", 2), "concrete": ("stone-brick", 2), "refined-concrete": ("concrete", .5), "barrel": ("steel-plate", 1)}
made, gone, item, seen = {}, {}, None, set()
for k, l in enumerate(open(sys.argv[1] if len(sys.argv) > 1 else H + "/run.plan"), 1):
    l = l.split(" #")[0].strip()
    if l.startswith("["): made, gone, item = {}, {}, None
    if m := re.match(r"recipe @\S+ (?:assembling|chemical)\S* (\S+)", l): item = m[1]
    elif m := re.match(r"carry (\S+) (\d+) in", l):
        if item in YIELD and m[1] == YIELD[item][0]: made[item] = made.get(item, 0) + int(m[2]) * YIELD[item][1]
        gone[m[1]] = gone.get(m[1], 0) + int(m[2])
    for m in re.finditer(r"have (\S+) >= (\d+)", l):
        if m[1] in made and made[m[1]] - gone.get(m[1], 0) < int(m[2]): print(f"{k:5} waits for {m[2]} {m[1]}: the block made {made[m[1]]:g} and has carried off {gone.get(m[1], 0)}")

"""Writes home.plan: the recipe changes of the three benches, each with a fresh in-hand (a hand left holding an
ingredient the new recipe does not take stays stuck for good)."""
import os, re
HERE = os.path.dirname(os.path.abspath(__file__))

def hand_files():
    src = open(os.path.join(HERE, "out", "yard.fkp")).read().splitlines()
    for b, y in ((1, 24), (2, 28), (3, 32)):
        ls = [l for l in src if l.startswith("e ") and l.split()[3].startswith(f"3,{y}")]
        assert len(ls) == 1, ls
        open(os.path.join(HERE, "out", f"hand{b}.fkp"), "w").write(f"fkp 3 hand{b}\n" + ls[0] + "\n")

def job(b, request, recipe, first=False):
    y = {1: 24, 2: 28, 3: 32}[b]
    if first:
        return [f"request @2,{y} requester-chest {request}", f"recipe @5,{y} assembling-machine-1 {recipe}"]
    return [f"request @2,{y} requester-chest {request}", f"decon 3,{y},3,{y}", "at +30s",
            f"recipe @5,{y} assembling-machine-1 {recipe}", f"paste out/hand{b}.fkp @0,0 ghosts"]

def decons(part, skip=("medium-electric-pole",)):
    out = []
    for l in open(os.path.join(HERE, "out", part + ".fkp")):
        w = l.split()
        if w[:1] == ["e"] and w[2] not in skip:
            x, y = w[3].split(",")[:2]
            out.append(f"decon {x},{y},{x},{y}")
    return out

def block(lines, ind="  "):
    return "\n".join(ind + l for l in lines)

nature = [(-51, 39), (-51, 41), (-49, 43), (-23, 81), (-22, 80), (-21, 80), (-20, 80), (-4, 84), (-3, 86), (0, 87), (-23, 78), (-23, 79), (-20, 78), (-20, 79), (-22, 79), (-21, 78), (-21, 79)]

hand_files()
works = ["when built yd",
         *job(1, "stone=200", "stone-furnace", True),
         *job(2, "iron-plate=100", "iron-gear-wheel", True),
         *job(3, "iron-plate=40 copper-cable=120", "electronic-circuit", True),
         "when made stone-furnace >= 38",
         *job(1, "copper-plate=60", "copper-cable"),
         "when made electronic-circuit >= 20 and made iron-gear-wheel >= 40",
         *job(2, "iron-gear-wheel=20 electronic-circuit=20 transport-belt=8", "lab"),
         "lb: paste out/labs.fkp @0,0 ghosts",
         "when made lab >= 2",
         *job(1, "iron-plate=200", "iron-gear-wheel"),
         *job(2, "copper-plate=30 iron-gear-wheel=30", "automation-science-pack"),
         *job(3, "copper-plate=30 iron-gear-wheel=30", "automation-science-pack"),
         "research electric-mining-drill automation",
         "when research electric-mining-drill",
         "save lab",
         *[f"decon {x},{y},{x},{y}" for x, y in nature],
         "paste out/frame2.fkp @0,0 ghosts",
         "paste out/rports.fkp @0,0 ghosts",
         *job(1, "copper-plate=120", "copper-cable"),
         *job(2, "iron-plate=60 copper-cable=180", "electronic-circuit"),
         "when made electronic-circuit >= 80",
         *job(3, "iron-plate=180 iron-gear-wheel=90 electronic-circuit=54", "electric-mining-drill"),
         "when made electric-mining-drill >= 17",
         "# the burner pits give back their hands, furnaces, drills and requesters",
         *decons("pits"),
         "decon -46,34,-46,34", "decon -23,74,-23,74", "decon -14,75,-14,75",
         "cp: paste out/iron1.fkp @0,0 ghosts",
         *job(1, "iron-plate=20 iron-gear-wheel=15 electronic-circuit=15", "inserter"),
         "when built cp",
         "save rows1",
         "# the second rows and the electric coal drills: cable and circuits first, gears beside them",
         *job(1, "copper-plate=200", "copper-cable"),
         *job(2, "iron-plate=60 copper-cable=200", "electronic-circuit"),
         *job(3, "iron-plate=250", "iron-gear-wheel"),
         "when have electronic-circuit >= 110 and have iron-gear-wheel >= 150",
         *job(1, "iron-plate=60 iron-gear-wheel=40 electronic-circuit=40", "inserter"),
         *job(2, "iron-plate=200 iron-gear-wheel=100 electronic-circuit=60", "electric-mining-drill"),
         "when have electric-mining-drill >= 22",
         "rw: paste out/iron2.fkp @0,0 ghosts",
         "paste medium-electric-pole @-19,77",
         "at +1m",
         *job(1, "copper-plate=100", "copper-cable"),
         *job(2, "iron-plate=60 copper-cable=150", "electronic-circuit"),
         *job(3, "iron-plate=60 iron-gear-wheel=30", "transport-belt"),
         "when built rw",
         "save rows2"]

plan = """# HOME, stage 1 of the opening, from the kickoff save `start`: ghosts and the kit's own stock only. (make_plan.py writes this.)
from start
paste out/frame.fkp @0,0 ghosts
paste out/pipes.fkp @0,0 ghosts
coalpit: paste out/coalpit.fkp @0,0 ghosts
paste out/pits.fkp @0,0 ghosts
[ pw: paste out/power.fkp @0,0 ghosts
  when built pw
  request @-16,-14 requester-chest uranium-fuel-cell=5   # a reserve: a late cell darkens the grid for good
  at +5m                                   # the reactor is warm: two more ports' chargers are too much for six panels
  paste out/ports.fkp @0,0 ghosts
]
[ when built coalpit
  carry coal 8 in @48,47 --name burner-mining-drill
  carry coal 8 in @52,50 --name burner-mining-drill
]
[ yd: paste out/yard.fkp @0,0 ghosts
""" + block(works) + "\n]\nend +60m\n"
open(os.path.join(HERE, "home.plan"), "w").write(plan)

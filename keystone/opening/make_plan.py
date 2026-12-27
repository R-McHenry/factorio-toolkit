"""Writes home.plan: the recipe changes of the three benches, each with a fresh in-hand (a hand left holding an
ingredient the new recipe does not take stays stuck for good)."""
import os, re
HERE = os.path.dirname(os.path.abspath(__file__))

def hand_files():
    src = open(os.path.join(HERE, "out", "yard.fkp")).read().splitlines()
    for b, y in ((1, -6), (2, -2), (3, 2)):
        ls = [l for l in src if l.startswith("e ") and l.split()[3].startswith(f"15,{y}")]
        assert len(ls) == 1, ls
        open(os.path.join(HERE, "out", f"hand{b}.fkp"), "w").write(f"fkp 3 hand{b}\n" + ls[0] + "\n")

def job(b, request, recipe, first=False):
    y = {1: -6, 2: -2, 3: 2}[b]
    if first:
        return [f"request @14,{y} requester-chest {request}", f"recipe @17,{y} assembling-machine-1 {recipe}"]
    return [f"request @14,{y} requester-chest {request}", f"decon 15,{y},15,{y}", "at +30s",
            f"recipe @17,{y} assembling-machine-1 {recipe}", f"paste out/hand{b}.fkp @0,0 ghosts"]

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

def P(name, label=None):
    return f"{label or name}: paste out/{name}.fkp @0,0 ghosts"

hand_files()
works = ["when built yd",
         *job(1, "stone=200", "stone-furnace", True),
         *job(2, "iron-plate=150", "iron-gear-wheel", True),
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
         
         "when research automation",
         "# the first assemblers, by the kit's three",
         *job(1, "copper-plate=120", "copper-cable"),
         "when research electric-mining-drill",
         *job(2, "iron-plate=60 copper-cable=120", "electronic-circuit"),
         "when have electronic-circuit >= 14 and have iron-gear-wheel >= 14",
         *job(3, "iron-plate=30 iron-gear-wheel=20 electronic-circuit=20", "assembling-machine-1"),
         "save lab",
         P("s_head"),
         "when have assembling-machine-1 >= 4",
         P("s_asm"),
         "when built s_asm",
         "# the Starter's own assemblers from here: the kit's benches make the last labs",
         "when have assembling-machine-1 >= 2",
         P("s_belt"),
         *job(3, "iron-plate=20 iron-gear-wheel=70 electronic-circuit=70 transport-belt=30", "lab"),
         "when have assembling-machine-1 >= 4",
         P("s_ins"),
         "when have assembling-machine-1 >= 4",
         P("s_drl"),
         "(",
         "[",
         "when have lab >= 6",
         "# nothing of the kit's benches is wanted any more: three assemblers, requesters and chests come back",
         *decons("yard"),
         "]",
         "[",
         "when have electric-mining-drill >= 8 and have inserter >= 6 and have transport-belt >= 60 and have requester-chest >= 2",
         *[f"decon {x},{y},{x},{y}" for x, y in nature],
         "paste out/frame2.fkp @0,0 ghosts",
         "paste out/rports.fkp @0,0 ghosts",
         "cp: paste out/iron1.fkp @0,0 ghosts",
         "at +6m",
         "save rows1",
         "# the burner pits give back their hands, furnaces, drills and requesters",
         *decons("pits"),
         "decon -43,34,-43,34", "decon -23,74,-23,74", "decon -14,75,-14,75", "decon -5,76,-5,76",
         "when have transport-belt >= 120 and have inserter >= 8 and have lab >= 6",
         P("s_redfeed"), P("s_red"), P("s_labs"),
         "when have electric-mining-drill >= 10 and have inserter >= 6 and have transport-belt >= 40",
         "rw: paste out/iron2.fkp @0,0 ghosts",
         "paste medium-electric-pole @-19,77",
         "paste medium-electric-pole @-10,77",
         "]",
         ")",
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
on queue repeat 1m when alert no-research do research automation electric-mining-drill logistic-science-pack steel-processing logistics fast-inserter military stone-wall gun-turret radar lamp repair-pack heavy-armor physical-projectile-damage-1 weapon-shooting-speed-1
decon -16,68,-11,71
[ yd: paste out/yard.fkp @0,0 ghosts
""" + block(works) + "\n]\nend +90m\n"
open(os.path.join(HERE, "home.plan"), "w").write(plan)

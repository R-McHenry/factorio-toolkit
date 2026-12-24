"""alba_bench.plan: Albatross's yard by her own plan (albatross.plan) on the base M11 leaves (save m11full2), then the load of her first trip to Aquilo; what other planets send never comes, all else must. python3.12 keystone/lab/albabench.py"""
import os, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(H, ".."), os.path.join(H, "lab")]
from techs import T, closure
know = [n for n in closure([n for n in T if n.endswith("solar-system-edge")])] + "rocket-turret efficiency-module stronger-explosives-3 stronger-explosives-4 physical-projectile-damage-6 weapon-shooting-speed-6 military-science-pack".split()
b = [l for l in open(f"{H}/albatross.plan").read().split("\n") if not l.startswith(("#", "from ", "on ", "end "))]
q = [l for l in open(f"{H}/aquilo.plan").read().split("\n") if "hub=albatross trip=" in l][:3]
i = next(k for k, l in enumerate(b) if l.strip() == "save albatross"); b[i:i + 1] = ["  save albatross", "  alba: game --file lua/lacks.lua hub=albatross", "  at +10m", *q]
out = ["# bench: Albatross's yard on M11's base (written by lab/albabench.py)", "from m11full2", "game --file lua/peace.lua 130,-300,460,-60 20,-160,190,-60", "game --file lua/know.lua " + " ".join(dict.fromkeys(know)),
  "game --file lua/benchstore.lua 209,10 ice=1200 carbon=600 carbon-fiber=1000 uranium-fuel-cell=60 calcite=2000 passive-provider-chest=3 iron-ore=600", "paste out/silo_port.fkp @0,0 ghosts", "[ decon 202,-108,202,-108", "  at +10s", "  paste out/plastic_lanes.fkp @0,0 ghosts force", "]", *[l.replace("at +90m", "at +20m") for l in b if l], "on lime repeat 60m when time > 0 do game --file lua/lend.lua 113,8 calcite=1000", "on look repeat 10m when time > 0 do game --file lua/lacks.lua hub=albatross", "end +600m", ""]
open(f"{H}/alba_bench.plan", "w").write("\n".join(out)); print(len(out), "lines")

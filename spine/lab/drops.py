"""python lab/drops.py: what each landing's spider is dropped against what is pasted from it (make_cargo's first trip of the planet)."""
import sys, re, collections
sys.path.insert(0, "C:/fk/spine")
from base import *
from make_cargo import TRIPS, floor
plan = open(os.path.join(HERE, "spine.plan"), encoding="utf8").read()
for planet, (trips, _) in TRIPS.items():
    blocks = re.findall(rf"^ *# {planet} \{{$(.*?)^ *# {planet} \}}$", plan, re.S | re.M)
    need, have = collections.Counter(), collections.Counter()
    for f in trips[0][0]:
        if not f.startswith("-"):
            for e in read_layout(os.path.join(OUT, f + ".fkp")).entities.values():
                need[e.name] += 1
            need.update({k: n for k, n in floor(f).items() if k != "ice-platform"})        # (ice platform is made on Aquilo)
    for l in "\n".join(blocks).splitlines():
        if " drop platform=" in l and not re.match(r"on down.2 ", l):        # the same drop, said again
            for k, v in re.findall(r"([\w-]+)=(\d+)", l.split("#")[0].split("drop ")[1]):
                have[k] += int(v) if k not in ("x", "y", "spiders") else 0
    lack = {k: f"{have[k]} of {n}" for k, n in need.items() if have[k] < n}
    print(f"{planet}: {', '.join(trips[0][0])}: lacks {lack or 'nothing'}")

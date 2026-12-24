"""The rule of ``scripts/timeplan/attacks.py`` against the fights of ``mines.jsonl`` and ``guns.jsonl``."""
import json, os, statistics, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from scripts.timeplan import attacks as A
WAR = {"none": [], "mine2": ["stronger-explosives-2", "stronger-explosives-3"], "mine4": [f"stronger-explosives-{i}" for i in (2, 3, 4, 5)],
       **{f"gun{n}": [f"physical-projectile-damage-{i}" for i in range(1, n + 1)] for n in (2, 4, 6)}}

def groups(name, *keys):
    G = {}
    for l in open(os.path.join(HERE, name)):
        r = json.loads(l); G.setdefault(tuple(r[k] for k in keys), []).append(r)
    return sorted(G.items())

off = []
for (name, st, evo, n), v in groups("mines.jsonl", "name", "stage", "evo", "n"):
    got = statistics.mean(x["lost"].get("land-mine", 0) for x in v); want = n * A.mines(evo, WAR[st], n); off.append(want / got)
    if "-v" in sys.argv: print(name, st, evo, n, f"{got:.1f} mines, rule {want:.1f}")
print(f"mines: {len(off)} settings, the rule over what was used: {min(off):.2f} to {max(off):.2f}, middle {statistics.median(off):.2f}; within a fifth: {sum(5/6 <= x <= 1.2 for x in off)}")
off = []
for (ammo, st, evo, n), v in groups("guns.jsonl", "ammo", "stage", "evo", "n"):
    if not all(x["held"] for x in v): continue
    got = statistics.mean(x["mags"] for x in v); want = n * A.magazines(ammo, evo, WAR[st])
    if "-v" in sys.argv: print(ammo, st, evo, n, f"{got:.1f} magazines, rule {want:.1f}")
    if got >= 20: off.append(want / got)
print(f"rounds: {len(off)} settings of 20 magazines and more: {min(off):.2f} to {max(off):.2f}, middle {statistics.median(off):.2f}")
print("evolution, attackers per 1,000 pollution, then what 1,000 pollution costs with no research: mines, yellow magazines, red magazines")
for e in (0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1):
    a = 1000 * A.attackers(e); print(f"  {e:.1f} {a:6.0f} {a * A.mines(e):6.1f} {a * A.magazines('firearm-magazine', e):8.0f} {a * A.magazines('piercing-rounds-magazine', e):7.0f}")

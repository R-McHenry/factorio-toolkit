"""Every trip of every planet in one table, for the bench's yard: python lab/freight.py > lab/.dock.lua [PLANET: the block's first]"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from make_cargo import load
out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out")
print(f'local FIRST = "{(sys.argv[1:] or ["vulcanus"])[0]}"')
print("local TRIPS = {")
ship = load(["albatross", "albatross_rail"], {"space-platform-starter-pack": 1, "space-platform-foundation": 2100}, ["railgun-turret"])       # the far ship itself
print('  ["ship"] = {' + ", ".join(f'["{k}"] = {n}' for k, n in sorted(ship.items())) + "},")
for planet in ("vulcanus", "fulgora", "gleba", "aquilo"):
    for l in open(os.path.join(out, f"cargo_{planet}.lua")):
        m = re.match(r'\s*\["(\w+)"\] = (\{[^}]*\})', l)
        if m:
            print(f'  ["{planet}-{m[1]}"] = {m[2]},')
        elif l.startswith("local FROM"):
            print("}\n" + l if planet == "aquilo" else "", end="")

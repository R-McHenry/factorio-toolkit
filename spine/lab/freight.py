"""Every trip of every planet in one table, for the bench's yard: python lab/freight.py > lab/.dock.lua"""
import os, re, sys
out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out")
print("local TRIPS = {")
for planet in ("vulcanus", "fulgora", "gleba", "aquilo"):
    for l in open(os.path.join(out, f"cargo_{planet}.lua")):
        m = re.match(r'\s*\["(\w+)"\] = (\{[^}]*\})', l)
        if m:
            print(f'  ["{planet}-{m[1]}"] = {m[2]},')
        elif l.startswith("local FROM"):
            print("}\n" + l if planet == "aquilo" else "", end="")

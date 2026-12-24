"""What the plan pastes on Nauvis, or sends up for the ships, that no machine of the plan makes and the kit does not bring in that number. python lab/unmade.py"""
import json, os, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
from make_all import ORDER
from make_cargo import makers, AS
AWAY = ("vulc", "fulg", "gleba", "aquilo", "scrap", "starter")
known, want = makers(), Counter()
for n in ORDER:
    if not n.startswith(AWAY):
        for p in files(n):
            for e in read_layout(p).entities.values():
                want[AS.get(e.name, e.name)] += 1
bad = {k: n for k, n in want.items() if k not in known}
for k, n in sorted(bad.items(), key=lambda t: -t[1]):
    print(f"{n:6} {k}")
print(len(bad), "kinds that nobody makes")

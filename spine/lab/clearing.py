"""Where pods can land: python lab/clearing.py PLANET X,Y FILE ...: the nearest clear 7x7 grounds to X,Y that no FILE stands on"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
planet, at, files = sys.argv[1], tuple(map(int, sys.argv[2].split(","))), sys.argv[3:]
bad = set(hard(planet)) | set().union(*(cells(read_layout(os.path.join(OUT, f + ".fkp"))) for f in files))
got = []
for r in range(0, 60):
    for x in range(at[0] - r, at[0] + r + 1):
        for y in range(at[1] - r, at[1] + r + 1):
            if max(abs(x - at[0]), abs(y - at[1])) == r and not any((a, b) in bad for a in range(x - 3, x + 4) for b in range(y - 3, y + 4)):
                if all(max(abs(x - a), abs(y - b)) >= 7 for a, b in got):
                    got.append((x, y))
    if len(got) >= 4:
        break
print(got)

"""python lab/wanted.py: what the ships ask for (out/cargo_*.lua), and which of it no Nauvis layout makes: item, trips, amounts"""
import glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
want, made = {}, {}
for f in glob.glob(os.path.join(OUT, "cargo_*.lua")):
    src = {}
    for trip, body in re.findall(r'\["(\w+)"\] = \{(.*?)\},?\n', open(f, encoding="utf8").read()):
        for it, n in re.findall(r'\["([\w-]+)"\] = (\d+)', body):
            want.setdefault(it, []).append((os.path.basename(f)[6:-4], trip, int(n)))
AWAY = ("gleba", "fulgora", "scrap", "vulcan", "aquilo", "albatross", "swallow", "lantern")
for f in glob.glob(os.path.join(OUT, "*.fkp")):
    if not os.path.basename(f).startswith(AWAY):
        for e in read_layout(f).entities.values():
            r = dict(e.attrs or ()).get("recipe")
            if r:
                made.setdefault(str(r).strip('"'), set()).add(os.path.basename(f)[:-4])
for it in sorted(want):
    if it not in made:
        print(it, *[f"{p}:{t}={n}" for p, t, n in want[it]])

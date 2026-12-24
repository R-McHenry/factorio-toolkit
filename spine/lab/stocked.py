"""What a ship is told to fetch from another planet, and whether that planet puts it by: every item of the trips' lists that FROM names a planet for, with the provider chests on that
planet's layouts whose hand is told its count (under), or that a maker of it feeds. A list that asks for what nobody puts by waits for ever, and a hold filled by hand on a bench hid two."""
import os, re, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
from make_cargo import TRIPS, KEEP, WAYS, HOME, FROM, load
want = {}
for planet, (trips, made) in TRIPS.items():
    for i, (files_, more) in enumerate(trips, 1):
        for k, n in load(files_, more, made).items():
            if FROM.get(k, "nauvis") not in ("nauvis", planet, "aboard"):
                want.setdefault((FROM[k], k), []).append(f"{planet} {i}: {n}")
    for name, l in [("keep", KEEP.get(planet, {}))] + list(WAYS.get(planet, {}).items()):
        for k, n in l.items():
            if FROM.get(k, "nauvis") not in ("nauvis", planet, "aboard"):
                want.setdefault((FROM[k], k), []).append(f"{planet} {name}: {n}")
for name, l in HOME.items():
    for k, n in l.items():
        if name != "all" and FROM.get(k, "nauvis") not in ("nauvis", "aboard"):
            want.setdefault((FROM[k], k), []).append(f"home from {name}: {n}")
FILES = {"vulcanus": "vulcan", "fulgora": ("fulgora", "scrap"), "gleba": "gleba", "aquilo": "aquilo"}
HAND = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
bad, LAYS = 0, {}
for (planet, item), who in sorted(want.items()):
    got = []
    if planet not in LAYS:
        LAYS[planet] = {f: read_layout(os.path.join(OUT, f)) for f in sorted(os.listdir(OUT)) if f.endswith(".fkp") and f.startswith(FILES[planet])}
    lays = LAYS[planet]
    makers = {tuple(c): dict(e.attrs).get("recipe") for lay in lays.values() for e in lay.entities.values() if dict(e.attrs).get("recipe") for c in lay.cells(CAT, e)}
    for f, lay in lays.items():
        chests = {tuple(lay.xy(e)) for e in lay.entities.values() if e.name == "passive-provider-chest"}
        for e in lay.entities.values():
            if "inserter" not in e.name:
                continue
            x, y = lay.xy(e)
            dx, dy = HAND[lay.dir(e) or 0]
            reach = 2 if e.name.startswith("long") else 1
            if (x - dx * reach, y - dy * reach) in chests:
                a = json.dumps({k: str(v) for k, v in dict(e.attrs).items()})
                if makers.get((x + dx * reach, y + dy * reach)) == item or f'\\"name\\":\\"{item}\\"' in a or f"'{item}'" in a or f'"{item}"' in a.replace("\\", ""):
                    m = re.search(r'constant\W+(\d+)', a)
                    got.append(f"{f[:-4]} {x},{y}" + (f" up to {m[1]}" if m else ""))
    bad += not got
    print(f"{'  ' if got else '! '}{planet} {item}: {'; '.join(got[:3]) or 'NOBODY PUTS IT BY'}   <- {', '.join(who)[:150]}")
print(bad, "items nobody puts by")

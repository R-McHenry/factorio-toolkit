"""What mines alone and guns alone take to kill a wave: the bench of the combat study (``combat/bench.py``, branch ``claude/combat``) with deep
fields of mines and nothing else, and with guns behind stone. A line a fight in ``mines.jsonl`` and ``guns.jsonl``.
``strips``: how deep a field has to be to hold alone, 64 tiles of front.
COMBAT=PATH/TO/combat python3.12 mines.py mines|guns|strips|strips2"""
import json, os, sys, time
sys.path.insert(0, os.environ.get("COMBAT", "/home/user/work/real/combat/combat"))
import bench
from designs import design, row

# the bench counts whole magazines: count what is gone from the one in use as well
PLAIN = "left = left + 10 - t.get_inventory(defines.inventory.turret_ammo).get_item_count(b.ammo[t.name])"
assert PLAIN in bench.READ
bench.READ = bench.READ.replace(PLAIN, PLAIN + " local q = t.get_inventory(defines.inventory.turret_ammo)[1] if q.valid_for_read then left = left + 1 - q.ammo / 10 end")

HERE = os.path.dirname(os.path.abspath(__file__))
WAR = {"none": [], "mine2": ["stronger-explosives-3"], "mine4": ["stronger-explosives-5"],
       "gun2": ["physical-projectile-damage-2"], "gun4": ["physical-projectile-damage-4"], "gun6": ["physical-projectile-damage-6"]}
for k, v in WAR.items():
    bench.STAGES[k] = {"research": v, "ammo": {"gun-turret": "firearm-magazine"}}


def field(pitch, rows, w=64):
    out = []
    for r in range(rows):
        out += row("land-mine", -4 - pitch * r, w, pitch, (r % 2) * (pitch // 2))
    return f"field{pitch}", out


def save(rows, name):
    with open(os.path.join(HERE, name + ".jsonl"), "a") as f:
        for r in rows:
            f.write(json.dumps({k: r[k] for k in ("name", "n", "evo", "stage", "seed", "sent", "killed", "alive", "base", "lost", "mags", "secs", "held")}
                               | {"stands": r["placed"].get("land-mine", 0), "ammo": r.get("ammo")}) + "\n")


if __name__ == "__main__":
    t0, what = time.time(), sys.argv[1]
    c = []
    if what == "mines":
        for evo in (0.0, 0.2, 0.35, 0.5, 0.65, 0.8, 0.95):
            for n in (10, 30, 100, 200):
                c += [bench.case(field(2, 50), n, evo, "none", seed=s, len=140) for s in (1, 2, 3)]
        for evo in (0.5, 0.8, 0.95):
            for st in ("mine2", "mine4"):
                c += [bench.case(field(2, 50), n, evo, st, seed=s, len=140) for s in (1, 2, 3) for n in (30, 100)]
        c += [bench.case(field(p, 100 // p), n, evo, "none", seed=s, len=140) for p in (1, 3, 4) for evo in (0.2, 0.65) for n in (30, 100) for s in (1, 2, 3)]
    elif what == "strips":
        for evo, st in ((0.2, "none"), (0.5, "none"), (0.7, "none"), (0.95, "none"), (0.95, "mine4")):
            c += [bench.case(field(2, r), n, evo, st, seed=s) for r in (4, 8, 12, 16, 24) for n in (50, 100, 200) for s in (1, 2, 3)]
        c = [dict(x, tag={"ammo": f"rows {len({e[2] for e in x['ents']})}"}) for x in c]
    elif what == "strips2":                                 # crowds past one group, and the last stretch before behemoths
        c = [bench.case(field(2, r), n, evo, "none", seed=s) for r in (4, 8, 12) for n in (400, 800) for evo in (0.2, 0.5, 0.7) for s in (1, 2, 3)]
        c += [bench.case(field(2, r), n, evo, "none", seed=s) for r in (4, 8, 12) for n in (100, 200) for evo in (0.8, 0.9) for s in (1, 2, 3)]
        c, what = [dict(x, tag={"ammo": f"rows {len({e[2] for e in x['ents']})}"}) for x in c], "strips"
    else:
        g = ("gun", 2)
        for evo in (0.0, 0.2, 0.35, 0.5, 0.65, 0.8, 0.95):
            for n in (10, 30, 100):
                for ammo in ("firearm-magazine", "piercing-rounds-magazine"):
                    for st in (("none", "gun2", "gun4", "gun6") if n == 30 else ("gun4",)):
                        c += [bench.case(design("solid:2", 3, (g, g, g, g)), n, evo, st, seed=s, ammo={"gun-turret": ammo}, tag=0) | {"tag": {"ammo": ammo}} for s in (1, 2)]
    rows = bench.run(c, batch=60)
    save(rows, what)
    print(len(rows), f"{time.time() - t0:.0f} s")

"""How far back a changed plan sends the run, and which words do it: python lab/back.py OLD NEW HOUR [GAME FOLDER]
OLD and NEW are two copies of this folder (the run's snapshot, and `.`). For the newest checkpoint before HOUR it names every started statement whose words, place or files differ.
Read it before a change goes to the run: a trigger at the plan's end counts as started from the first minute, and a word changed in one costs everything."""
import os, re, sys
sys.path.insert(0, "C:/fk")
import fk.planner.checkpoints as C
from fk.planner import plan as P
old, new, hour = sys.argv[1], sys.argv[2], float(sys.argv[3])
game = sys.argv[4] if len(sys.argv) > 4 else "C:/fk/.game/spine"


def read(d):
    p = os.path.join(d, "spine.plan")
    f = next(getattr(P, n) for n in ("load", "read", "parse", "parse_file", "read_plan", "load_plan") if hasattr(P, n))
    try:
        return f(p)
    except Exception:
        return f(open(p, encoding="utf8").read())


a, b = read(old), read(new)
cs = [c for c in C._newest_first(os.path.join(game, "checkpoints")) if c[0] <= hour * 216000]
known = {}
print("goes on from", next((f"{t / 216000:.2f} h" for t, _, key, path in cs if C._key(b, C._entries(path), new, known) == key), "the start"))
for t, _, key, path in cs[:1]:
    for place, started, acted in sorted(C._entries(path)):
        x, y = (C._parts(p, place, acted, d) if started else () for p, d in ((a, old), (b, new)))
        if x != y:
            print(f"  {t / 216000:.2f} h {place}  {str(x[0])[:150]}\n      now {str(y[0])[:150]}" + ("  (its file)" if x[:1] == y[:1] else ""))

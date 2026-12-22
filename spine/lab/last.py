"""python lab/last.py [N]: the last N statements of every play by the game's clock, and how far each game is."""
import re, sys
n = int(sys.argv[1]) if len(sys.argv) > 1 else 2
for f, p in (("spine", "spine"), ("spine-survey", ".vulcanus"), ("spine-fulgora", ".fulgora"), ("spine-gleba", ".gleba"), ("spine-lab", ".aquilo")):
    try:
        L = [l.rstrip() for l in open(f"C:/fk/.game/{f}/plays/{p}.log", encoding="utf8", errors="replace") if re.search(r"tick +\d+", l)]
    except OSError:
        continue
    L.sort(key=lambda l: int(re.search(r"tick +(\d+)", l)[1]))
    print(f + p.replace("spine", ""))
    for l in L[-n:]:
        print("  " + l[:170])

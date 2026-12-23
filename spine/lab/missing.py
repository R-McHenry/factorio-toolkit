"""python lab/missing.py FOLDER [SURFACE] [--fix FILE.lua]: what spine.plan wants on a surface, of the files pasted there so far, and does not stand as drawn: gone, still a
ghost, turned another way, or a machine with another trade. The latest file at a cell is the one that counts. (strays.py asks the other way round.)"""
import collections, re, subprocess, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
folder, surface = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "nauvis"
KINDS = ("belt", "splitter", "inserter", "pipe-to-ground", "pump")           # what works only the way it is turned
stands, ghosts = {}, set()
for l in subprocess.run([sys.executable, "-m", "fk", "game", "--file", os.path.join(HERE, "lab", "stands.lua"), surface, "--sim", "--folder", folder], capture_output=True, text=True).stdout.splitlines():
    w = l.split(" ")
    if len(w) == 6:
        for x, y in {(int(float(w[1]) // 1) - i, int(float(w[2]) // 1) - j) for i in (0, float(w[1]) % 1 == 0) for j in (0, float(w[2]) % 1 == 0)}:      # what is even wide stands on a line
            if w[0][0] == "?":
                ghosts.add((w[0][1:], x, y))
            else:
                stands[x, y, w[0]] = int(w[3]), w[4], w[5]
want, by = {}, {}                          # cell: piece; piece: its cells
def drop(cells):
    for c in cells:
        for q in by.pop(want.get(c), ()):
            want.pop(q, None)
for l in open(os.path.join(HERE, "spine.plan"), encoding="utf8"):
    l = l.split("#")[0]
    m = re.search(r"paste out/([\w.]+)\.fkp @0,0(?: ghosts)?(?: on ([\w-]+))?", l)
    if m and (m.group(2) or "nauvis") == surface:
        lay = read_layout(os.path.join(OUT, m.group(1) + ".fkp"))
        for k, e in lay.entities.items():
            if e.name.startswith(("land-mine", "tile")) or k.startswith("+stands"):
                continue
            cells = [tuple(c) for c in lay.cells(CAT, e)]
            p = (m.group(1), e.name, tuple(lay.xy(e)), lay.dir(e) or 0, str(e.attr("ug") or "-"), str(e.attr("recipe") or "-"))
            drop(cells)
            want.update({c: p for c in cells}); by[p] = cells
    m = re.search(r"decon (-?\d+),(-?\d+),(-?\d+),(-?\d+)(?: on ([\w-]+))?", l)
    if m and (m.group(5) or "nauvis") == surface:
        drop(rect(*map(int, m.groups()[:4])))
size, bad = collections.Counter(p[0] for p in by), collections.defaultdict(list)
for p in by:
    f, name, (x, y), d, ug, trade = p
    s = stands.get((x, y, name))
    if not s:
        bad[f].append(("ghost" if (name, x, y) in ghosts else "gone", name, x, y))
    elif any(k in name for k in KINDS) and s[0] != d or ug != "-" and not s[1].startswith(ug):
        bad[f].append((f"turned {s[0]} {s[1]}, drawn {d} {ug}", name, x, y))
    elif "assembling" in name and trade != "-" and s[2] != trade:
        bad[f].append((f"makes {s[2]}, drawn {trade}", name, x, y))
for f, b in sorted(bad.items(), key=lambda a: -len(a[1])):
    gone = sum(1 for q in b if q[0] in ("gone", "ghost"))
    print(f"{f}: {len(b)} of {size[f]}" + ("  (not pasted yet)" if gone > .9 * size[f] and size[f] > 9 else "  " + "; ".join(" ".join(map(str, q)) for q in sorted(b)[:6]) + (" ..." if len(b) > 6 else "")))
print(sum(map(len, bad.values())), "of", len(by), "not as drawn on", surface)

"""Does the spider reach what it pastes? python lab/reached.py FILE X,Y [X,Y ...]: the pieces of out/FILE.fkp further than twenty-one cells from every one of these stands."""
import sys
sys.path.insert(0, "C:/fk/spine")
from base import *
stands = [tuple(map(float, a.split(","))) for a in sys.argv[2:]]
lay = read_layout(os.path.join(OUT, sys.argv[1] + ".fkp"))
out = [(e.name, lay.xy(e)) for k, e in lay.entities.items() if not k.startswith("+stands") and not any(max(abs(lay.xy(e)[0] - x), abs(lay.xy(e)[1] - y)) <= 20 for x, y in stands)]
print(len(out), "out of reach", *(f"{n}@{x},{y}" for n, (x, y) in out[:12]))

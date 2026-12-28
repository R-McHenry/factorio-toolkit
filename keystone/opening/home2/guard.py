"""Writes guard.fkp: eight blocks of six gun turrets, twenty rounds asked for each, on the side the raid came from (north:
first biters seen at minute 115 at 35,-166, by a nest at 29,-155; then in at the north and round the east), and
t_guard.lua (TEST ONLY: the rounds put in by script).   python3.12 keystone/opening/home2/guard.py"""
import glob, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); OP = os.path.dirname(HERE); ROOT = os.path.dirname(os.path.dirname(OP))
sys.path.insert(0, ROOT)
from fk.api import *
CAT = Catalog.load()
g = read_terrain(os.path.join(OP, "ground.txt"))
off = set(g.blocking()) | set(g.cliffs) | {c for v in g.rocks.values() for c in v}
stand = read_reading(os.path.join(OP, "oil", "home60.json")).layout
taken = {tuple(c) for e in stand.entities.values() for c in stand.cells(CAT, e)}
for f in (os.path.join(HERE, "home2.fkp"),):
    l = read_layout(f); taken |= {tuple(c) for e in l.entities.values() for c in l.cells(CAT, e)}
WANT = [(-8, -62), (12, -62), (32, -62), (52, -62), (72, -58), (96, -36), (136, 8), (136, 50)]
rows, spots = [], []
def free(x, y):      # a block three turrets wide, two deep, its top left cell at x, y, with a cell's margin
    return all((x + i, y + j) not in off | taken for i in range(-1, 7) for j in range(-1, 5))
for k, (wx, wy) in enumerate(WANT):
    x, y = min(((x, y) for x in range(wx - 12, wx + 13) for y in range(wy - 12, wy + 13) if free(x, y)),
               key=lambda p: (p[0] - wx) ** 2 + (p[1] - wy) ** 2)
    spots.append((x, y))
    taken |= {(x + i, y + j) for i in range(6) for j in range(4)}
    for i in range(3):
        for j in range(2):
            rows.append(f"e g/{k}_{i}{j} gun-turret {x + 2 * i + 1},{y + 2 * j + 1} items='[{{\"id\":{{\"name\":\"firearm-magazine\"}},\"items\":{{\"in_inventory\":[{{\"inventory\":1,\"stack\":0,\"count\":20}}]}}}}]'")
    rows.append(f"e g/p{k} medium-electric-pole {x - 1},{y + 1}")
open(os.path.join(HERE, "guard.fkp"), "w").write("\n".join(["fkp 3 guard"] + rows) + "\n")
open(os.path.join(HERE, "t_guard.lua"), "w").write("""-- TEST ONLY: twenty magazines into every gun turret that has fewer than five (the guards' rounds given)
for _, t in pairs(game.surfaces.nauvis.find_entities_filtered{name = "gun-turret", force = "player"}) do
  local i = t.get_inventory(defines.inventory.turret_ammo)
  if i.get_item_count() < 5 then i.insert{name = "firearm-magazine", count = 20} end
end
""")
print(spots)

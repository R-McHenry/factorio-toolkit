"""Writes .game/mod/gleb-farm-clear.lua: the game's own answer to what robots would do before the farm's ghosts stand
(wild things under its pieces mined, water under them filled). Run after gleb_farm_make.py."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
G = read_terrain(os.path.join(ROOT, "keystone", "fields", "gleb_base.ground"))
lay = read_layout(os.path.join(ROOT, ".game", "mod", "gleb-farm.fkp")); cat = Catalog.load()
cells = sorted({c for e in lay.entities.values() for c in lay.cells(cat, e)})
wet = [c for c in cells if c in set(G.blocking())]
def lst(cs): return "{" + ",".join(f"{{{x},{y}}}" for x, y in cs) + "}"
towers = lst(sorted(min(lay.cells(cat, e)) for e in lay.entities.values() if e.name == "agricultural-tower"))
open(os.path.join(ROOT, ".game", "mod", "gleb-farm-clear.lua"), "w").write(f"""local s = game.planets.gleba.surface
local t = {{}} for _, c in ipairs({lst(wet)}) do t[#t + 1] = {{name = "landfill", position = c}} end s.set_tiles(t, true, false)
local n = 0 for _, c in ipairs({lst(cells)}) do for _, e in pairs(s.find_entities_filtered{{area = {{{{c[1], c[2]}}, {{c[1] + 1, c[2] + 1}}}}}}) do
  if e.valid and e.force.name ~= "player" and e.force.name ~= "enemy" and e.type ~= "resource" then e.destroy() n = n + 1 end end end
-- and the wild plants a tower would reach: it harvests them too, and their wood would lie on the fruit belt for good
for _, at in ipairs({towers}) do for _, e in pairs(s.find_entities_filtered{{type = {{"tree", "plant"}}, area = {{{{at[1] - 12, at[2] - 12}}, {{at[1] + 13, at[2] + 13}}}}}}) do
  if e.name ~= "yumako-tree" and e.name ~= "jellystem" then e.destroy() n = n + 1 end end end
rcon.print("filled " .. #t .. ", cleared " .. n)
""")
print(len(cells), "cells,", len(wet), "wet")

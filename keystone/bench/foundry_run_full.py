import sys, time; sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from foundry_bench import *
STAMP = "local r={} for _,e in pairs(game.surfaces.nauvis.find_entities_filtered{area={{997,120},{1031,162}},force='player'}) do r[#r+1]=e.unit_number..' '..e.name..' '..e.position.x..','..e.position.y..' '..e.direction end rcon.print(table.concat(r,';'))"
def stamp(): return set(fk("game","--sim","--folder",B,STAMP).strip().split(";"))
window("10-20 min", 10, full=True)
old = stamp(); paste("C", "iron-4-4-2"); new = stamp()
print("C growth: stood", len(old), "gone or changed", len(old - new), "now", len(new), flush=True)
window("C after growth, 2 min", 2, "C"); window("C after growth, +5", 5, "C", True)
t = time.time()
for i in range(6): window(f"3h window {i+1} (30 min)", 30, "ABC", i in (0, 5))
print("real", time.time() - t)

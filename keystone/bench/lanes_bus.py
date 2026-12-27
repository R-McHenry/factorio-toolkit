"""The small bus of lanes_bus.fk, one design, compiled and run: python3.12 keystone/bench/lanes_bus.py FOLDER (under .game/).
Sources and drains as lanes_bench.py's; drains are counted item by item, and every belt line is read for two items."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lanes_bench as B
sys.path.insert(0, B.ROOT)
from fk.api import *

force(research="logistics")
d = elaborate("keystone/bench/lanes_bus.fk"); t = asks(d)
r = route(d, standing_layout(d), t, options=Options(effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt"))))
j = judge(d, r.layout, t, routed=r)
print(j.verdict, len(r.layout.entities), "pieces")
for f in (*d.findings, *j.findings):
    if not f.warning: print("ERR", f.code, f.where, f.msg[:300])
if not j.verdict.complete: sys.exit(1)
os.makedirs(B.FOLDER, exist_ok=True)
pasted = os.path.join(B.FOLDER, "bus.fkp"); write_layout(r.layout, pasted)

X, Y = 40, 40
ins = [B.src(n, x, y, side, item=item) for n, item, x, y, side in
       (("gc0", "electronic-circuit", 40, 1, "e"), ("gc1", "electronic-circuit", 40, 4, "e"), ("cu0", "copper-plate", 0, 25, "w"),
        ("cu1", "copper-plate", 0, 28, "w"), ("fe0", "iron-plate", 0, 49, "w"), ("fe1", "iron-plate", 0, 52, "w"))]
outs = [B.out(n, x, y, side) for n, x, y, side in (("gc_user", 40, 76, "e"), ("cu_user", 40, 92, "e"), ("fe_user", 40, 108, "e"),
        ("gc_end", 22, 130, "s"), ("cu_end", 16, 130, "s"), ("fe_end0", 10, 130, "s"), ("fe_end1", 11, 130, "s"))]

READ = r'''
local S, o = storage.lanes, {}
o[#o + 1] = "tick " .. game.tick
for _, q in ipairs(S.src) do
  o[#o + 1] = "in " .. q.n .. " " .. (4800 - q.e.get_item_count(q.item))
  q.e.get_inventory(defines.inventory.chest).clear()
  q.e.insert{name = q.item, count = 4800}
end
for _, q in ipairs(S.drain) do
  local parts = {"out " .. q.n}
  for _, c in pairs(q.e.get_inventory(defines.inventory.chest).get_contents()) do parts[#parts + 1] = c.name .. "=" .. c.count end
  q.e.get_inventory(defines.inventory.chest).clear()
  o[#o + 1] = table.concat(parts, " ")
end
rcon.print(table.concat(o, "\n"))
'''
MIXED = r'''
local mixed, has = 0, {}
for _, e in pairs(game.surfaces.nauvis.find_entities_filtered{type = {"transport-belt", "underground-belt", "splitter"}}) do
  for i = 1, e.get_max_transport_line_index() do local n = 0
    for _, c in pairs(e.get_transport_line(i).get_contents()) do n = n + 1 has[c.name] = (has[c.name] or 0) + c.count end
    if n > 1 then mixed = mixed + 1 end end end
rcon.print("belt lines with two items: " .. mixed .. "; on belts " .. serpent.line(has))
'''

F = B.FOLDER
if not os.path.exists(os.path.join(F, "planner")): B.fk("sim", "start", "--kickoff", "--folder", F, keep=True)
B.fk("sim", "stop", "--folder", F); B.fk("sim", "start", "--folder", F); B.fk("sim", "load", "start", "--folder", F, keep=True)
B.lua('''local s = game.surfaces.nauvis s.request_to_generate_chunks({60, 110}, 6) s.force_generate_chunk_requests()
for _, e in pairs(s.find_entities_filtered{area = {{20, 20}, {110, 200}}, type = {"tree", "simple-entity", "resource", "cliff", "fish"}}) do e.destroy() end
local t = {} for i = 20, 109 do for j = 20, 199 do t[#t + 1] = {name = "grass-1", position = {i, j}} end end s.set_tiles(t) rcon.print("ground")''')
B.paste(pasted, X, Y)
B.rig([dict(i=0, x=X, y=Y, ins=ins, outs=outs)])

def read():
    rows = [l.split() for l in B.lua(READ).splitlines() if l.startswith(("tick", "in ", "out "))]
    return int(rows[0][1]), rows[1:]

B.fk("sim", "run", "60s", "--folder", F, keep=True)
t0, _ = read()
B.fk("sim", "run", "100s", "--folder", F, keep=True)
t1, rows = read()
secs = (t1 - t0) / 60
for row in rows:
    if row[0] == "in": print(f"in  {row[1]:8} {int(row[2]) / secs:5.1f}/s")
    else: print(f"out {row[1]:8}", "  ".join(f"{a} {int(b) / secs:.1f}/s" for a, b in (p.split("=") for p in row[2:])) or "nothing")
print(B.lua(MIXED).strip())
print(B.fk("sim", "stop", "--folder", F).strip()[-80:])

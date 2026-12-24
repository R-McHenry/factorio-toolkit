"""miss.py SURFACE FILE...: writes lab/live/.miss.lua, which says what pieces of out/FILE.fkp do not stand on SURFACE as drawn (fk compare looks at Nauvis only),
what stands turned another way or was never drawn, and which pipes hold another fluid than most of their net"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from base import *
W = []
for n in sys.argv[2:]:
    l = read_layout(f"out/{n}.fkp")
    for k, e in l.entities.items():
        d = l.dir(e)
        W.append((e.name, *l.xy(e), -1 if d is None or e.name in ("pipe", "substation") or "pole" in e.name else d, k.split("/")[0] if e.name in ("pipe", "pipe-to-ground") else ""))
open("lab/live/.miss.lua", "w", newline="\n").write(f"local s = game.surfaces['{sys.argv[1]}'] local nets = {{}} local all = {{" + ",".join('{"%s",%d,%d,%d,"%s"}' % w for w in W) + """} for _, q in pairs(all) do
  local ok, d
  for _, e in pairs(s.find_entities_filtered{area = {{q[2] + 0.05, q[3] + 0.05}, {q[2] + 0.95, q[3] + 0.95}}, force = 'player'}) do
    if e.name == q[1] then ok, d = true, e.direction
      if q[5] ~= '' then local f = 'empty' for k in pairs(e.get_fluid_contents()) do f = k end nets[q[5]] = nets[q[5]] or {} nets[q[5]][f] = (nets[q[5]][f] or 0) + 1 end end end
  if not ok then rcon.print('missing ' .. q[1] .. ' ' .. q[2] .. ',' .. q[3]) elseif q[4] >= 0 and q[4] ~= d then rcon.print('turned ' .. q[1] .. ' ' .. q[2] .. ',' .. q[3] .. ' ' .. q[4] .. ' is ' .. d) end
end
for n, f in pairs(nets) do if next(f, next(f)) then rcon.print('mixed ' .. n .. ' ' .. serpent.line(f)) end end local have, x0, y0, x1, y1 = {}, 1e9, 1e9, -1e9, -1e9
for _, q in pairs(all) do have[q[1] .. q[2] .. ',' .. q[3]] = true x0 = math.min(x0, q[2]) y0 = math.min(y0, q[3]) x1 = math.max(x1, q[2]) y1 = math.max(y1, q[3]) end
for _, e in pairs(s.find_entities_filtered{area = {{x0, y0}, {x1 + 1, y1 + 1}}, force = 'player', type = {'pipe', 'pipe-to-ground', 'transport-belt', 'underground-belt', 'inserter'}}) do
  local x, y = math.floor(e.position.x), math.floor(e.position.y) if not have[e.name .. x .. ',' .. y] then rcon.print('extra ' .. e.name .. ' ' .. x .. ',' .. y) end end
rcon.print(game.tick / 216000)""")

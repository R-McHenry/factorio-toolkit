-- fk game --file lab/heat.lua SURFACE: the towers, the warmest and coldest heat pipe, how many pipes and machines are frozen, the turbines' power.
local s = game.surfaces[... or "aquilo"]
local out = {string.format("%.2f h", game.tick / 216000)}
for _, e in pairs(s.find_entities_filtered{name = "heating-tower"}) do
  out[#out + 1] = string.format("tower %d,%d %.0f deg fuel %d", e.position.x, e.position.y, e.temperature, e.get_fuel_inventory().get_item_count())
end
for _, e in pairs(s.find_entities_filtered{name = "heat-exchanger"}) do out[#out + 1] = string.format("exchanger %.0f", e.temperature) end
local lo, hi, at, cold, n = 1e9, 0, nil, 0, 0
for _, e in pairs(s.find_entities_filtered{name = "heat-pipe"}) do
  local t = e.temperature
  n = n + 1
  if t < 30 then cold = cold + 1 end
  if t < lo then lo, at = t, e.position end
  hi = math.max(hi, t)
end
if at then out[#out + 1] = string.format("%d pipes %.0f..%.0f deg, coldest %d,%d, %d below 30", n, lo, hi, at.x, at.y, cold) end
local frozen = {}
for _, e in pairs(s.find_entities_filtered{force = "player"}) do
  if e.frozen then frozen[e.name] = (frozen[e.name] or 0) + 1 end
end
out[#out + 1] = "frozen " .. serpent.line(frozen)
rcon.print(table.concat(out, "\n"))

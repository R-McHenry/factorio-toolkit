-- where the construction robots are and what they are about: counts by 40-cell square, by orders, by charge
local s = game.surfaces.nauvis
local by, ord, low, n = {}, {}, 0, 0
for _, r in pairs(s.find_entities_filtered{type = "construction-robot"}) do
  n = n + 1
  local k = math.floor(r.position.x / 40) * 40 .. "," .. math.floor(r.position.y / 40) * 40
  by[k] = (by[k] or 0) + 1
  local q = r.robot_order_queue
  local o = "idle"
  if q and q[1] then
    o = "order" .. tostring(q[1].type)
    for name, id in pairs(defines.robot_order_type) do if id == q[1].type then o = name end end
    if q[1].target then o = o .. ":" .. q[1].target.name end
  end
  ord[o] = (ord[o] or 0) + 1
  if r.energy < 300000 then low = low + 1 end
end
rcon.print("in the air " .. n .. ", low " .. low .. " " .. serpent.line(by) .. "\n" .. serpent.line(ord))
for _, p in pairs(s.find_entities_filtered{name = "roboport"}) do
  local c = p.logistic_cell
  rcon.print(p.position.x .. "," .. p.position.y .. " charging " .. c.charging_robot_count .. " waiting " .. c.to_charge_robot_count .. " docked con " .. c.stationed_construction_robot_count .. " log " .. c.stationed_logistic_robot_count)
end

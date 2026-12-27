-- the bench only (nuclear on the real ground): a test load on the main grid, beside the reactors. ARGS: MW (0 takes it off)
local s, F = game.surfaces.nauvis, game.forces.player
local mw = tonumber(ARGS.words[1])
local main = s.find_entities_filtered{position = {163.5, -191.5}, type = "electric-pole"}[1].electric_network_id
local e = s.find_entities_filtered{name = "electric-energy-interface"}[1]
if not e then
  for _, p in pairs(s.find_entities_filtered{area = {{279, 30}, {345, 135}}, type = "electric-pole"}) do
    if p.electric_network_id == main then
      local at = s.find_non_colliding_position("electric-energy-interface", p.position, 3, 1)
      if at then e = s.create_entity{name = "electric-energy-interface", position = at, force = F}
        if e.is_connected_to_electric_network() and e.electric_network_id == main then break end
        e.destroy() e = nil end
    end
  end
end
assert(e, "no place for the load")
local per = mw * 1e6 / 60
e.power_production = 0 e.electric_buffer_size = math.max(per * 2, 1) e.power_usage = per e.energy = 0
rcon.print("load " .. mw .. " MW at " .. e.position.x .. "," .. e.position.y)

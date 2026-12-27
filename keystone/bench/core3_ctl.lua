-- the bench only, core3. ARGS: platform (the taker of rockets, robots in the yard's ports, the grids of what was pasted joined
-- to the source's) | head X Y K (the lane head whose first cell is X,Y runs K of 60 ticks) | take NAME@X,Y ... | pipe FLUID X Y | rest (every source shut)
local s, F = game.surfaces.nauvis, game.forces.player
local w = ARGS.words
if w[1] == "platform" then
  F.technologies["space-platform"].researched = true
  F.technologies["space-platform-thruster"].researched = true
  local p = F.create_space_platform{name = "yard", planet = "nauvis", starter_pack = "space-platform-starter-pack"}
  p.apply_starter_pack()
  local sec = p.hub.get_requester_point().add_section()
  sec.set_slot(1, {value = {type = "item", name = "space-platform-foundation", quality = "normal", comparator = "="}, min = 1000000, max = 1000000, import_from = "nauvis"})
  local n = 0
  for _, e in pairs(s.find_entities_filtered{area = {{205, 289}, {237, 306}}, name = "roboport"}) do
    e.get_inventory(defines.inventory.roboport_robot).insert{name = "logistic-robot", count = 20} n = n + 1 end
  local main = s.find_entities_filtered{position = {-12.5, 200.5}, type = "electric-pole"}[1]
  local joined = 0
  for _, q in ipairs(s.find_entities_filtered{type = "electric-pole"}) do
    if q.electric_network_id ~= main.electric_network_id then
      q.get_wire_connector(defines.wire_connector_id.pole_copper, true).connect_to(main.get_wire_connector(defines.wire_connector_id.pole_copper, true), false)
      joined = joined + 1
    end
  end
  local dead = {}
  for _, e in ipairs(s.find_entities_filtered{type = {"assembling-machine", "inserter", "lab", "furnace", "rocket-silo", "roboport"}, force = F}) do
    if not e.is_connected_to_electric_network() then dead[#dead + 1] = e.name .. "@" .. e.position.x .. "," .. e.position.y end end
  rcon.print("platform; yard ports " .. n .. "; grids joined by the bench " .. joined .. "; without power " .. #dead .. " " .. table.concat(dead, " ", 1, math.min(#dead, 8)))
elseif w[1] == "head" then
  local x, y, k = tonumber(w[2]), tonumber(w[3]), tonumber(w[4])
  local gate = s.find_entities_filtered{position = {x + .5, y - .5}, type = "transport-belt"}[1]
  local clk = s.find_entities_filtered{position = {-15.5, 195}, name = "arithmetic-combinator"}[1]
  local G = defines.wire_connector_id.circuit_green
  local cb = gate.get_or_create_control_behavior()
  cb.circuit_enable_disable = true
  cb.circuit_condition = {first_signal = {type = "virtual", name = "signal-T"}, comparator = "<", constant = k}
  gate.get_wire_connector(G, true).connect_to(clk.get_wire_connector(defines.wire_connector_id.combinator_output_green, true), false)
  rcon.print("head " .. x .. " runs " .. k .. " of 60")
elseif w[1] == "take" then    -- NAME@X,Y (the piece's north-west cell)
  local n = 0
  for i = 2, #w do
    local name, x, y = w[i]:match("^([%w-]+)@(-?%d+),(-?%d+)$")
    for _, e in pairs(s.find_entities_filtered{area = {{x + .2, y + .2}, {x + .8, y + .8}}, name = name}) do e.destroy() n = n + 1 end
  end
  rcon.print("taken " .. n)
elseif w[1] == "pipe" then    -- FLUID X Y: an endless source in that cell
  assert(s.create_entity{name = "infinity-pipe", position = {tonumber(w[3]) + .5, tonumber(w[4]) + .5}, force = F}).set_infinity_pipe_filter{name = w[2], percentage = 1, mode = "at-least"}
  rcon.print("pipe " .. w[2] .. " at " .. w[3] .. "," .. w[4])
elseif w[1] == "rest" then
  for _, c in pairs(s.find_entities_filtered{name = "infinity-chest"}) do c.set_infinity_container_filter(1, nil) c.get_inventory(defines.inventory.chest).clear() end
  for _, p in pairs(s.find_entities_filtered{name = "infinity-pipe"}) do p.set_infinity_pipe_filter(nil) p.clear_fluid_inside() end
  for _, p in pairs(F.platforms) do p.destroy() end
  F.cancel_current_research()
  rcon.print("sources shut")
end

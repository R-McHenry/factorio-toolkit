-- the bench only: a fusion plant pasted at X,Y: its first filling, power to start, cells, and a load. ARGS: feed X,Y LOAD_MW | state
local s, F = game.surfaces.nauvis, game.forces.player
if ARGS.words[1] == "feed" then
  local x, y = ARGS.words[2]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
  local r = s.find_entities_filtered{name = "fusion-reactor"}[1]
  local c = s.create_entity{name = "infinity-chest", position = {x - 1.5, y + 23.5}, force = F} 
  for i = 1, 4 do r.insert{name = "fusion-power-cell", count = 5} end
  r.insert_fluid{name = "fluoroketone-cold", amount = 1000}
  local p = s.create_entity{name = "substation", position = {x + 12, y + 22}, force = F} s.create_entity{name = "substation", position = {x + 12, y + 4}, force = F}
  local e = s.create_entity{name = "electric-energy-interface", position = {x + 16, y + 23}, force = F} e.power_production = 12e6 / 60 e.electric_buffer_size = 12e6      -- 12 MW to start with
  local l = s.create_entity{name = "electric-energy-interface", position = {x + 19, y + 23}, force = F} l.power_production = 0 l.power_usage = tonumber(ARGS.words[3]) * 1e6 / 60 l.electric_buffer_size = tonumber(ARGS.words[3]) * 1e6
  rcon.print("fed, reactor cells " .. r.get_item_count("fusion-power-cell"))
else local o = {}
  for _, e in pairs(s.find_entities_filtered{name = {"fusion-reactor", "fusion-generator", "cryogenic-plant"}}) do local st for k, v in pairs(defines.entity_status) do if v == e.status then st = k end end
    o[#o + 1] = e.name .. " " .. tostring(st) .. " " .. serpent.line(e.get_fluid_contents()) end
  local q = s.find_entities_filtered{name = "substation"}[1].electric_network_statistics for k, v in pairs(q.output_counts) do o[#o + 1] = "made by " .. k .. " " .. math.floor(q.get_flow_count{name = k, category = "output", precision_index = defines.flow_precision_index.one_minute} * 60 / 1e6 + 0.5) .. " MW, " .. math.floor(v / 1e6) .. " MJ in all" end
  rcon.print(table.concat(o, "\n")) end

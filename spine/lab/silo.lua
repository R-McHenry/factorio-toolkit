-- the bench's silo: its state, what is in its rocket, what the network has of what the ship is short of
local s = game.surfaces.nauvis
local silo = s.find_entities_filtered{name = "rocket-silo"}[1]
local st = "" for k, v in pairs(defines.rocket_silo_status) do if v == silo.rocket_silo_status then st = k end end
rcon.print("silo " .. st .. " parts " .. silo.rocket_parts .. " rocket " .. tostring(silo.rocket ~= nil))
for name, id in pairs{rocket = defines.inventory.rocket_silo_rocket, trash = defines.inventory.rocket_silo_trash} do
  local inv = silo.get_inventory(id) if inv then local o = {} for _, i in pairs(inv.get_contents()) do o[#o + 1] = i.name .. " " .. i.count end rcon.print(name .. ": " .. table.concat(o, ", ")) end
end
local net = s.find_logistic_network_by_position(silo.position, "player")
rcon.print(net and ("robots " .. net.available_logistic_robots .. "/" .. net.all_logistic_robots) or "no network")
for _, p in pairs(game.forces.player.platforms) do for _, sec in pairs(p.hub.get_logistic_sections().sections) do for _, f in pairs(sec.filters) do if f.value then
  local h = p.hub.get_item_count(f.value.name)
  if h < (f.min or 0) then rcon.print(f.value.name .. " " .. h .. "/" .. f.min .. " net " .. (net and net.get_item_count(f.value.name) or "?")) end
end end end end
for _, r in pairs(silo.get_logistic_point() or {}) do local o = {} for _, f in pairs(r.filters or {}) do o[#o + 1] = f.name .. " " .. f.count end rcon.print("asks " .. table.concat(o, ", ")) end

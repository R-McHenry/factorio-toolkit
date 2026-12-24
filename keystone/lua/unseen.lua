-- reading only: chests of the robots' kinds that no network reaches, on every planet
for _, s in pairs(game.surfaces) do for _, e in pairs(s.find_entities_filtered{type = "logistic-container", force = "player"}) do local p = e.get_logistic_point(defines.logistic_member_index.logistic_container)
  if not s.find_logistic_network_by_position(e.position, "player") then rcon.print(s.name .. " " .. e.name .. " " .. math.floor(e.position.x) .. "," .. math.floor(e.position.y) .. " holds " .. e.get_inventory(1).get_item_count()) end end end rcon.print("end")

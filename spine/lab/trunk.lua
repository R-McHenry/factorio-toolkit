for _, s in pairs(game.surfaces) do for _, e in pairs(s.find_entities_filtered{type = "spider-vehicle"}) do
  local h = {} for _, c in pairs(e.get_inventory(defines.inventory.spider_trunk).get_contents()) do h[#h + 1] = c.name .. " " .. c.count end
  local r = {} for _, sec in pairs(e.get_logistic_sections().sections) do for _, q in pairs(sec.filters) do if q.value then r[#r + 1] = q.value.name .. " " .. q.min end end end
  local c = e.logistic_cell
  rcon.print(string.format("%s %s %.0f,%.0f trunk %s | asks %s | bots %s energy %s", tostring(e.entity_label), s.name, e.position.x, e.position.y, table.concat(h, ", "), table.concat(r, ", "),
    c and (c.stationed_construction_robot_count .. " there, charging " .. c.charging_robot_count .. ", radius " .. c.construction_radius) or "no cell", e.grid and math.floor(e.grid.available_in_batteries) or "-"))
end end

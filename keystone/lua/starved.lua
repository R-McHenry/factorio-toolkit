-- what requester chests ask for that the robots hold none of, and where. A look, nothing changed.
local T = {} for _, s in pairs(game.surfaces) do for _, e in pairs(s.find_entities_filtered{name = "requester-chest", force = "player"}) do local n = s.find_logistic_network_by_position(e.position, "player")
  for _, q in pairs(e.get_logistic_sections().sections) do for i = 1, q.filters_count do local f = q.get_slot(i) if f.value and f.min and f.min > 0 and e.get_item_count(f.value.name) == 0 and (not n or n.get_item_count(f.value.name) <= 0) then
    local k = s.name .. " " .. f.value.name T[k] = (T[k] or "") .. " " .. math.floor(e.position.x) .. "," .. math.floor(e.position.y) end end end end end
for k, v in pairs(T) do rcon.print(k .. ":" .. v:sub(1, 160)) end

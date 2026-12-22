-- the bench's silo and its platform: rockets flown, what the hub holds of what it asks for
local f = game.forces.player
rcon.print("rockets launched " .. f.rockets_launched .. ", at " .. string.format("%.1f", game.tick / 3600) .. " min")
for _, p in pairs(f.platforms) do
  local h, lack, n = p.hub, {}, 0
  for _, s in pairs(h.get_logistic_sections().sections) do for _, q in pairs(s.filters) do if q.value then
    local have = h.get_item_count(q.value.name)
    n = n + 1
    if have < q.min then lack[#lack + 1] = q.value.name .. " " .. have .. "/" .. q.min end
  end end end
  rcon.print(p.name .. " at " .. tostring(p.space_location and p.space_location.name) .. " asks for " .. n .. ", lacks: " .. table.concat(lack, ", "))
end

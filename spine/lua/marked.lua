-- chests ordered out and what they still hold
local s = game.surfaces.nauvis
for _, e in pairs(s.find_entities_filtered{to_be_deconstructed = true}) do
  local i = e.get_inventory(defines.inventory.chest)
  if i and e.type ~= "item-entity" and not i.is_empty() then rcon.print(e.name .. " " .. e.position.x .. "," .. e.position.y .. " " .. serpent.line(i.get_contents())) end
end
rcon.print("items on the ground marked " .. s.count_entities_filtered{type = "item-entity", to_be_deconstructed = true} .. ", all marked " .. s.count_entities_filtered{to_be_deconstructed = true})

-- TEST ONLY: twenty magazines into every gun turret that has fewer than five (the guards' rounds given)
for _, t in pairs(game.surfaces.nauvis.find_entities_filtered{name = "gun-turret", force = "player"}) do
  local i = t.get_inventory(defines.inventory.turret_ammo)
  if i.get_item_count() < 5 then i.insert{name = "firearm-magazine", count = 20} end
end

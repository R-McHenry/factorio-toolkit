-- the bench only: a block of turrets under a Vulcanus worm's way. ARGS put X,Y cols=N rows=N ammo=NAME rounds=N ppd=LEVEL wss=LEVEL [skip=1: the first worm is gone] [bait=X,Y: four loaded turrets] | look
local s = game.planets.vulcanus.surface or game.planets.vulcanus.create_surface() local f, kv = game.forces.player, ARGS.kv
if ARGS.words[1] == "put" then s.request_to_generate_chunks({-20, -130}, 7) s.force_generate_chunk_requests()
  if kv.skip then for _, e in pairs(s.find_entities_filtered{type = "segmented-unit", area = {{-100, -230}, {40, -100}}}) do e.destroy() end s.request_to_generate_chunks({-60, -280}, 9) s.force_generate_chunk_requests() end
  for i = 1, 6 do f.technologies["physical-projectile-damage-" .. i].researched = i <= tonumber(kv.ppd) f.technologies["weapon-shooting-speed-" .. i].researched = i <= tonumber(kv.wss) end
  local x, y = ARGS.words[2]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y) local n = 0
  for _, e in pairs(s.find_entities_filtered{area = {{x - 2, y - 2}, {x + 2 * kv.cols + 2, y + 2 * kv.rows + 2}}}) do if e.force.name ~= "enemy" then e.destroy() end end
  for i = 0, kv.cols - 1 do for j = 0, kv.rows - 1 do local e = s.create_entity{name = "gun-turret", position = {x + 2 * i + 1, y + 2 * j + 1}, force = f} if e then n = n + e.insert{name = kv.ammo, count = tonumber(kv.rounds)} end end end
  if kv.bait then local a, b = kv.bait:match("(-?%d+),(-?%d+)") for i = 0, 3 do s.create_entity{name = "gun-turret", position = {tonumber(a) + 2 * i, tonumber(b)}, force = f}.insert{name = kv.ammo, count = 10} end end
  rcon.print(n .. " rounds in; bullets +" .. f.get_ammo_damage_modifier("bullet") .. " turret +" .. f.get_turret_attack_modifier("gun-turret") .. " speed +" .. f.get_gun_speed_modifier("bullet"))
end
local t, r = s.find_entities_filtered{name = "gun-turret"}, 0 for _, e in pairs(t) do r = r + e.get_inventory(defines.inventory.turret_ammo).get_item_count() end
rcon.print("turrets " .. #t .. " rounds " .. r)
for _, e in pairs(s.find_entities_filtered{type = "segmented-unit", area = {{-250, -420}, {120, 0}}}) do rcon.print(e.name .. string.format(" at %d,%d hp %d", e.position.x, e.position.y, e.health)) end

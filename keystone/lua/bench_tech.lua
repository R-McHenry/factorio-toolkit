-- the bench only: research exactly the technologies named (NAME or NAME=LEVEL), and nothing else
local f = game.forces.player
for _, t in pairs(f.technologies) do t.researched = false end
local n, bad = 0, ""
for _, w in ipairs(ARGS.words) do local t = f.technologies[w] if t then t.researched = true n = n + 1 else bad = bad .. " " .. w end end
for k, v in pairs(ARGS.kv) do local t = f.technologies[k] if t then t.level = tonumber(v) n = n + 1 else bad = bad .. " " .. k end end
f.reset_technology_effects()
rcon.print(n .. " known" .. (bad ~= "" and (", no such:" .. bad) or "") .. " | bullet " .. f.get_ammo_damage_modifier("bullet") .. " turret " .. f.get_turret_attack_modifier("gun-turret")
  .. " rocket " .. f.get_ammo_damage_modifier("rocket") .. " railgun " .. f.get_ammo_damage_modifier("railgun"))

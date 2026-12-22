-- the bench only: the endless techs stand where the run will have them: stronger explosives 8 done, everything else at its first endless level
local f = game.forces.player
for _, t in pairs(f.technologies) do if t.prototype.max_level > 1000 and t.level > t.prototype.level then t.level = t.prototype.level end end
f.technologies["stronger-explosives-7"].level = tonumber(ARGS.kv.explosives or 8) + 1
for _, n in pairs{"physical-projectile-damage-6", "weapon-shooting-speed-6"} do f.technologies[n].researched = true end
f.reset_technology_effects()
rcon.print("rocket " .. f.get_ammo_damage_modifier("rocket") .. " bullet " .. f.get_ammo_damage_modifier("bullet") .. " turret " .. f.get_turret_attack_modifier("gun-turret") .. " railgun " .. f.get_ammo_damage_modifier("railgun"))

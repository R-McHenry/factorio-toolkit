-- written by vulc_worm_block.py. GIVEN (second shipment): home's studies below, and in the hub of the ship over
-- Vulcanus (flown there) 96 gun turrets and 576 piercing magazines. Nothing else; nothing on the ground is touched.
local F = game.forces.player
for _, t in pairs({"gun-turret", "military", "military-2", "military-science-pack", "physical-projectile-damage-1", "physical-projectile-damage-2", "physical-projectile-damage-3", "physical-projectile-damage-4", "physical-projectile-damage-5", "weapon-shooting-speed-1", "weapon-shooting-speed-2", "weapon-shooting-speed-3", "weapon-shooting-speed-4"}) do F.technologies[t].researched = true end
local hub for _, p in pairs(F.platforms) do hub = p.hub end
local main = hub.get_inventory(defines.inventory.hub_main)
for n, k in pairs({["gun-turret"] = 96, ["piercing-rounds-magazine"] = 576}) do local got = main.insert{name = n, count = k} if got < k then rcon.print("HUB SHORT " .. n .. " " .. (k - got)) end end
rcon.print("hub stocked; bullet +" .. F.get_ammo_damage_modifier("bullet") .. " turret +" .. F.get_turret_attack_modifier("gun-turret") .. " speed +" .. F.get_gun_speed_modifier("bullet"))

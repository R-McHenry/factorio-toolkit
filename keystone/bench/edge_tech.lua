-- the bench only: research the list in ARGS.words with all before it; platforms of earlier runs go
local F=game.forces.player
local function res(n) local t=F.technologies[n] if not t then rcon.print("no tech "..n) return end if t.researched then return end for p in pairs(t.prerequisites) do res(p) end t.researched=true end
for _,n in ipairs(ARGS.words) do res(n) end
for _,p in pairs(F.platforms) do p.destroy(1) end
rcon.print("bullet "..F.get_ammo_damage_modifier("bullet").." rocket "..F.get_ammo_damage_modifier("rocket").." railgun "..F.get_ammo_damage_modifier("railgun").." rate "..F.get_gun_speed_modifier("railgun"))

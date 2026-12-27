-- the bench only: research (prerequisites with it), no platforms of earlier runs, a new one over Nauvis. ARGS: techs
local F=game.forces.player
local function res(n) local t=F.technologies[n] if not t then rcon.print("no tech "..n) return end if t.researched then return end for p in pairs(t.prerequisites) do res(p) end t.researched=true end
for _,n in ipairs(ARGS.words) do res(n) end
for _,p in pairs(F.platforms) do p.destroy(1) end
rcon.print("bullet "..F.get_ammo_damage_modifier("bullet").." rocket "..F.get_ammo_damage_modifier("rocket").." hands "..F.bulk_inserter_capacity_bonus)

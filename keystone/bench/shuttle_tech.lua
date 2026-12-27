-- the bench only: research the list in ARGS.words (prerequisites with it), no bullet damage; platforms of earlier runs go
local F=game.forces.player
local function res(n) local t=F.technologies[n] if not t then rcon.print("no tech "..n) return end if t.researched then return end for p in pairs(t.prerequisites) do res(p) end t.researched=true end
for _,n in ipairs(ARGS.words) do res(n) end
local r={} for n,t in pairs(F.technologies) do if t.researched then r[#r+1]=n end end if ARGS.kv.dmg then for i=1,tonumber(ARGS.kv.dmg) do F.technologies["physical-projectile-damage-"..i].researched=true end end
rcon.print("researched "..#r.." dmg "..F.get_ammo_damage_modifier("bullet"))
for _,p in pairs(F.platforms) do p.destroy(1) end

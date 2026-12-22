-- the bench only: a platform from nothing, its techs researched, its hub stocked. ARGS: name=P planet=nauvis item=count ...
-- military techs only as far as the first four packs go, as the run will have them when it first flies (utility=1: one step more)
local kv = ARGS.kv
local f = game.forces.player
f.research_all_technologies()
for _, t in pairs(f.technologies) do
  if (t.name:find("^physical%-projectile%-damage%-6") and not kv.utility) or t.name:find("^physical%-projectile%-damage%-7") or t.name:find("^weapon%-shooting%-speed%-[67]") then t.researched = false end
end
local p = f.create_space_platform{name = kv.name, planet = kv.planet or "nauvis", starter_pack = "space-platform-starter-pack"}
p.apply_starter_pack()
for k, v in pairs(kv) do if prototypes.item[k] then p.hub.insert{name = k, count = tonumber(v)} end end
rcon.print(p.surface.name .. " hub " .. p.hub.position.x .. "," .. p.hub.position.y .. " turret bonus " .. f.get_ammo_damage_modifier("bullet") .. " " .. f.get_turret_attack_modifier("gun-turret"))

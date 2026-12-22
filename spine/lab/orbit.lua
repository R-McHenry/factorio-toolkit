-- the bench only: a platform from nothing, its techs researched, its hub stocked. ARGS: name=P planet=nauvis item=count ...
local kv = ARGS.kv
local f = game.forces.player
f.research_all_technologies()
local p = f.create_space_platform{name = kv.name, planet = kv.planet or "nauvis", starter_pack = "space-platform-starter-pack"}
p.apply_starter_pack()
for k, v in pairs(kv) do if prototypes.item[k] then p.hub.insert{name = k, count = tonumber(v)} end end
rcon.print(p.surface.name .. " hub " .. p.hub.position.x .. "," .. p.hub.position.y)

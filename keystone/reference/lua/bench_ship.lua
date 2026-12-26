-- the bench only: a platform stands over nauvis. ARGS: name=P
local f = game.forces.player
for _, p in pairs(f.platforms) do p.destroy(1) end
local p = f.create_space_platform{name = ARGS.kv.name, planet = "nauvis", starter_pack = "space-platform-starter-pack"}
p.apply_starter_pack()
rcon.print(p.surface.name)

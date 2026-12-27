-- the bench only: a new platform over Nauvis
local F=game.forces.player
for _,p in pairs(F.platforms) do p.destroy(1) end
local p=F.create_space_platform{name="shuttle",planet="nauvis",starter_pack="space-platform-starter-pack"}
p.apply_starter_pack()
rcon.print(p.surface.name)

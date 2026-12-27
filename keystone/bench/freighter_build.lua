-- the bench only: a new platform over Nauvis
local F=game.forces.player
if not ARGS.words[1] or ARGS.words[1]=="x" then for _,p in pairs(F.platforms) do p.destroy(1) end end
local p=F.create_space_platform{name=ARGS.words[2] or "freighter",planet="nauvis",starter_pack="space-platform-starter-pack"}
p.apply_starter_pack()
rcon.print(p.surface.name)

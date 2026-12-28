local F=game.forces.player
local p=F.create_space_platform{name=ARGS.words[1],planet="aquilo",starter_pack="space-platform-starter-pack"}
p.apply_starter_pack()
rcon.print(p.surface.name)

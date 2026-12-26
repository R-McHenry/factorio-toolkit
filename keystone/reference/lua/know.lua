-- the bench only: the technologies named are known, nothing else changes; and fifty cells for the kit's reactor
local f = game.forces.player for _, w in ipairs(ARGS.words) do f.technologies[w].researched = true end
for _, e in pairs(game.surfaces.nauvis.find_entities_filtered{type = "reactor"}) do rcon.print("cells " .. e.insert{name = "uranium-fuel-cell", count = 50}) end

-- TEST ONLY (a private game): the spider loaded and set near a nest, evolution as at minute 65. Words: X Y
local x, y = tonumber(ARGS.words[1]), tonumber(ARGS.words[2])
local s = game.surfaces.nauvis
s.request_to_generate_chunks({490, -190}, 5) s.request_to_generate_chunks({x, y}, 3) s.force_generate_chunk_requests()
game.forces.player.chart(s, {{300, -320}, {600, 30}})
game.forces.player.technologies["gun-turret"].researched = true
game.forces.enemy.set_evolution_factor(0.05, s)
local u = s.find_entities_filtered{name = "spidertron"}[1]
u.teleport({x, y})
local t = u.get_inventory(defines.inventory.spider_trunk)
t.insert{name = "gun-turret", count = 80} t.insert{name = "firearm-magazine", count = 1000} t.insert{name = "construction-robot", count = 90}

-- the bench only: a robot network over a module whose hands read the stock. ARGS at=X,Y: a powered port at that place, no robots in it.
local s = game.surfaces.nauvis local x, y = ARGS.kv.at:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
for _, e in pairs(s.find_entities_filtered{area = {{x - 6, y - 3}, {x + 6, y + 3}}, type = {"tree", "simple-entity", "cliff"}}) do e.destroy() end
s.create_entity{name = "electric-energy-interface", position = {x - 4, y}, force = "player"} s.create_entity{name = "medium-electric-pole", position = {x - 2.5, y - .5}, force = "player"}
local p = s.create_entity{name = "roboport", position = {x, y}, force = "player"} p.energy = 1e8 rcon.print("port " .. tostring(p.valid))

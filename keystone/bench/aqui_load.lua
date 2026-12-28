-- the bench only. ARGS: X Y MW : what the block's load draws
local s = game.planets.aquilo.surface
local X, Y, mw = tonumber(ARGS.words[1]), tonumber(ARGS.words[2]), tonumber(ARGS.words[3])
local l = s.find_entities_filtered{area = {{X - 12, Y - 8}, {X + 50, Y + 30}}, name = "electric-energy-interface"}[1]
l.power_usage = mw * 1e6 / 60 l.electric_buffer_size = mw * 1e6 / 60
rcon.print("load " .. mw .. " MW")

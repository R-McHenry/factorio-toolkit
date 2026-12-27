-- the bench only: what takes an output belt's packs. ARGS: X,Y ROW all|ITEM  (ITEM: only that one is taken, its lane keeps moving)
local s = game.surfaces.nauvis
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local l = s.find_entities_filtered{position = {x - 4, y + tonumber(ARGS.words[2]) + 0.5}, type = "loader"}[1]
if ARGS.words[3] == "all" then l.set_filter(1, nil) l.loader_filter_mode = "none"
elseif ARGS.words[3] == "none" then l.loader_filter_mode = "whitelist" l.set_filter(1, "wood")
else l.loader_filter_mode = "whitelist" l.set_filter(1, ARGS.words[3]) end
rcon.print("drain " .. ARGS.words[3])

-- the bench only: the drain of a belt output at port X,Y made to take nothing (stop) or all (go). ARGS: X,Y stop|go
local s = game.surfaces.nauvis
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local c = s.find_entities_filtered{position = {x - 5.5, y + 0.5}, name = "infinity-chest"}[1]
local inv = c.get_inventory(defines.inventory.chest)
if ARGS.words[2] == "go" then inv.set_bar() c.remove_unfiltered_items = true else c.remove_unfiltered_items = false inv.set_bar(2) end
rcon.print(ARGS.words[2])

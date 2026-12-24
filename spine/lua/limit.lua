-- How many of its item a maker's hand keeps in store, set in the hand's own window, from afar.   limit.lua X,Y N [surface=nauvis]
local x, y = ARGS.words[1]:match("^(-?%d+),(-?%d+)$")
local e = game.surfaces[ARGS.kv.surface or "nauvis"].find_entities_filtered{type = "inserter", position = {tonumber(x) + 0.5, tonumber(y) + 0.5}}[1]
if not e then rcon.print("no hand at " .. ARGS.words[1]) return end
local b = e.get_or_create_control_behavior()
local c = b.logistic_condition
c.constant = tonumber(ARGS.words[2])
c.fulfilled = nil
b.logistic_condition = c
rcon.print(e.name .. " " .. ARGS.words[1] .. " keeps " .. b.logistic_condition.constant .. " of " .. tostring(b.logistic_condition.first_signal and b.logistic_condition.first_signal.name))

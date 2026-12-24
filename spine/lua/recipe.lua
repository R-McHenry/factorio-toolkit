-- A machine's recipe chosen in its own window, from afar.   recipe.lua X,Y RECIPE [surface=nauvis]
local x, y = ARGS.words[1]:match("^(-?%d+),(-?%d+)$")
local e = game.surfaces[ARGS.kv.surface or "nauvis"].find_entities_filtered{type = "assembling-machine", position = {tonumber(x) + 0.5, tonumber(y) + 0.5}}[1]
local r = game.forces.player.recipes[ARGS.words[2]]
if not e then rcon.print("no machine at " .. ARGS.words[1]) return end
if not (r and r.enabled) then rcon.print(ARGS.words[2] .. " is not known yet") return end
e.set_recipe(r)
rcon.print(e.name .. " " .. ARGS.words[1] .. " makes " .. tostring(e.get_recipe() and e.get_recipe().name))

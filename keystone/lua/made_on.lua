-- what the platform "bench" has made in all, and what its machines do (the play's table counts nauvis only). ARGS: ITEM ...
local s for _, p in pairs(game.forces.player.platforms) do if p.name == "bench" then s = p.surface end end
local st = {} for k, v in pairs(defines.entity_status) do st[v] = k end
local q = game.forces.player.get_item_production_statistics(s) local o = {} for _, n in ipairs(ARGS.words) do o[#o + 1] = n .. " " .. q.get_input_count(n) end
rcon.print("tick " .. game.tick .. " made: " .. table.concat(o, ", "))
for _, e in pairs(s.find_entities_filtered{type = "assembling-machine"}) do rcon.print(e.name .. " " .. math.floor(e.position.x) .. "," .. math.floor(e.position.y) .. " " .. st[e.status] .. " " .. serpent.line(e.get_inventory(defines.inventory.crafter_input).get_contents()):gsub('quality = "normal"', ""):sub(1, 260) .. " " .. serpent.line(e.get_fluid_contents())) end

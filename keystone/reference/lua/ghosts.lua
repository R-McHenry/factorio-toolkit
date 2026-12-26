-- what a ship has lost and not built again, and what its hold still has of it. ARGS: x
local p for _, q in pairs(game.forces.player.platforms) do p = q end local s, g = p.surface, {}
for _, e in pairs(s.find_entities_filtered{type = "entity-ghost"}) do g[e.ghost_name] = (g[e.ghost_name] or 0) + 1 end
local o = {} for _, i in pairs(p.hub.get_inventory(defines.inventory.hub_main).get_contents()) do o[i.name] = i.count end
rcon.print("ghosts " .. serpent.line(g) .. " floor ghosts " .. s.count_entities_filtered{type = "tile-ghost"} .. " | hold " .. serpent.line(o))

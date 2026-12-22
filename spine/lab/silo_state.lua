-- the bench only: the silo's state, and its rocket parts topped up. ARGS: platform surface
local silo = game.surfaces.nauvis.find_entities_filtered{name = "rocket-silo"}[1]
local st for k, v in pairs(defines.rocket_silo_status) do if v == silo.rocket_silo_status then st = k end end
if silo.rocket_parts < 50 and st == "building_rocket" then silo.rocket_parts = 50 end
local s = game.surfaces[ARGS.words[1]]
local cargo = silo.get_inventory(defines.inventory.rocket_silo_attached_cargo_unit)
local tg = silo.transitional_request_target
rcon.print(string.format("%.1f %s for %s cargo %s", game.tick / 3600, st, tostring(tg and tg.name), cargo and serpent.line(cargo.get_contents()) or "-"))
local hub = {} for _, i in pairs(s.platform.hub.get_inventory(defines.inventory.hub_main).get_contents()) do hub[i.name] = i.count end
rcon.print("hub " .. serpent.line(hub) .. " ghosts " .. s.count_entities_filtered{name = "entity-ghost"} .. " floor " .. s.count_entities_filtered{name = "tile-ghost"})

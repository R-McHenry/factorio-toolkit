-- the bench only: on ARGS surface=S, the ghosts by name, what the pad, the robots and the hub over it hold
local s = game.surfaces[ARGS.kv.surface]
local c, t = {}, {} for _, g in pairs(s.find_entities_filtered{name = {"entity-ghost", "tile-ghost"}}) do c[g.ghost_name] = (c[g.ghost_name] or 0) + 1 end
rcon.print(string.format("%.1f min, ghosts ", game.tick / 3600) .. serpent.line(c))
for _, p in pairs(s.find_entities_filtered{name = "cargo-landing-pad"}) do for _, i in pairs(p.get_inventory(defines.inventory.cargo_landing_pad_main).get_contents()) do t[i.name] = i.count end end
rcon.print("pad " .. serpent.line(t))
for _, n in pairs(game.forces.player.logistic_networks[s.name] or {}) do rcon.print("network: robots " .. n.available_construction_robots .. "/" .. n.all_construction_robots .. " build, " .. n.available_logistic_robots .. "/" .. n.all_logistic_robots .. " carry, ports " .. #n.cells) end
for _, p in pairs(game.forces.player.platforms) do if p.space_location and p.space_location.name == s.name then local h = {} for _, i in pairs(p.hub.get_inventory(defines.inventory.hub_main).get_contents()) do h[i.name] = i.count end rcon.print("hub " .. serpent.line(h)) end end
rcon.print("low power: " .. (function() local n = 0 for _, e in pairs(s.find_entities_filtered{force = "player"}) do if e.valid and (e.status == defines.entity_status.no_power or e.status == defines.entity_status.low_power) then n = n + 1 end end return n end)())

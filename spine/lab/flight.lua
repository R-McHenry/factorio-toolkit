-- where a platform is and what it holds and has lost. ARGS: surface
local s = game.surfaces[ARGS.words[1]]
local p, st = s.platform, nil
for k, v in pairs(defines.space_platform_state) do if v == p.state then st = k end end
local hub = {}
for _, i in pairs(p.hub.get_inventory(defines.inventory.hub_main).get_contents()) do hub[i.name] = i.count end
local ammo, low, dmg, fl = 0, 0, 0, {}
for _, t in pairs(s.find_entities_filtered{type = "ammo-turret"}) do
  local n = t.get_inventory(defines.inventory.turret_ammo).get_item_count()
  ammo = ammo + n
  if n < 5 then low = low + 1 end
end
for _, e in pairs(s.find_entities_filtered{force = "player"}) do if e.is_entity_with_health and e.get_health_ratio() < 1 then dmg = dmg + 1 end end
for _, t in pairs(s.find_entities_filtered{type = "thruster"}) do fl[#fl + 1] = serpent.line(t.get_fluid_contents()) end
local g = {}
for _, e in pairs(s.find_entities_filtered{name = "entity-ghost"}) do g[e.ghost_name] = (g[e.ghost_name] or 0) + 1 end
rcon.print(string.format("%.1f min %s speed %.2f at %s next %s dist %s", game.tick / 3600, st, p.speed * 60, tostring(p.space_location and p.space_location.name), tostring(p.space_connection and p.space_connection.name), tostring(p.distance)))
rcon.print("turret rounds " .. ammo .. " low " .. low .. " damaged " .. dmg .. " ghosts " .. serpent.line(g) .. " floor ghosts " .. s.count_entities_filtered{name = "tile-ghost"} .. " weight " .. p.weight)
rcon.print("thrusters " .. table.concat(fl, " "))
rcon.print("hub " .. serpent.line(hub))

-- one JSON line on the rig: way, speed, what it used since the start (from the statistics of its surface), what is lost, what is near
local s for _, p in pairs(game.forces.player.platforms) do s = p.surface end
if not (s and s.platform and s.platform.hub) then rcon.print('{"lost":true,"tick":' .. game.tick .. '}') return end
local p, o = s.platform, {tick = game.tick} o.d, o.v, o.at, o.way, o.hub = p.distance, p.speed * 60, p.space_location and p.space_location.name, p.space_connection and p.space_connection.name, p.hub.health
o.used, o.near, o.n, o.kills, o.low = {}, {}, {}, {}, {}
local st = game.forces.player.get_item_production_statistics(s) for k, v in pairs(st.output_counts) do o.used[k] = v end
for _, e in pairs(s.find_entities_filtered{type = "asteroid"}) do local k = e.name:match("^(%a+)") o.near[k] = (o.near[k] or 0) + 1 end
for _, e in pairs(s.find_entities_filtered{force = "player", type = {"ammo-turret", "electric-turret", "thruster", "cargo-bay"}}) do o.n[e.name] = (o.n[e.name] or 0) + 1
  if e.type ~= "thruster" and e.type ~= "cargo-bay" then o.kills[e.name] = (o.kills[e.name] or 0) + e.kills end if e.type == "ammo-turret" and e.get_inventory(defines.inventory.turret_ammo).is_empty() then o.low[e.name] = (o.low[e.name] or 0) + 1 end end
o.pieces = s.count_entities_filtered{force = "player"} o.tiles = s.count_tiles_filtered{name = "space-platform-foundation"}
local i = s.find_entities_filtered{name = "electric-energy-interface"}[1] if i then local e = game.forces.player.get_entity_build_count_statistics and s.find_entities_filtered{name = "substation"}[1] if e then local q = e.electric_network_statistics for k, v in pairs(q.input_counts) do o.used["MJ " .. k] = math.floor(v / 1e6) end end end
-- where pieces are missing: every piece lost leaves a ghost. Key: name, side (W C E), five-row band
o.ghosts = {} for _, e in pairs(s.find_entities_filtered{type = "entity-ghost"}) do local x, y = e.position.x, e.position.y local k = e.ghost_name .. " " .. (x < -20 and "W" or x > 20 and "E" or "C") .. math.floor(y / 5) * 5 o.ghosts[k] = (o.ghosts[k] or 0) + 1 end
-- big and huge ones within 20 cells of the hub: kind, place, health
o.weak = 0 for _, e in pairs(s.find_entities_filtered{name = "railgun-turret"}) do if e.energy < 1e7 then o.weak = o.weak + 1 end end      -- railguns without the 10 MJ for a shot
o.close = {} for _, e in pairs(s.find_entities_filtered{type = "asteroid", position = {0, 0}, radius = 20}) do if e.name:match("^[bh]") then o.close[#o.close + 1] = e.name:match("^(%a+)") .. " " .. math.floor(e.position.x) .. "," .. math.floor(e.position.y) .. " " .. math.floor(e.health) end end
o.hold = {} for _, n in ipairs{"railgun-ammo", "uranium-rounds-magazine", "rocket", "fast-transport-belt", "gun-turret", "railgun-turret", "space-platform-foundation", "repair-pack"} do o.hold[n] = p.hub.get_item_count(n) end
rcon.print(helpers.table_to_json(o))

-- a close look at a ship under way. ARGS: surface
local s = game.surfaces[ARGS.words[1]]
if not s then rcon.print("the ship is gone") return end
local p = s.platform
local near = {}
for _, e in pairs(s.find_entities_filtered{type = "asteroid"}) do local k = e.name:match("^(%a+)") near[k] = (near[k] or 0) + 1 end
local hugeat = {} for _, e in pairs(s.find_entities_filtered{type = "asteroid"}) do if e.name:find("^huge") then hugeat[#hugeat + 1] = string.format("%d,%d %d", e.position.x, e.position.y, e.health) end end
local r, dmg, low = {}, 0, {}
for _, t in pairs(s.find_entities_filtered{name = "railgun-turret"}) do r[#r + 1] = t.get_inventory(defines.inventory.turret_ammo).get_item_count() .. "/k" .. t.kills .. "/s" .. t.status end
for _, e in pairs(s.find_entities_filtered{force = "player"}) do if e.is_entity_with_health and e.get_health_ratio() < 1 then dmg = dmg + 1 low[#low + 1] = e.name .. "@" .. math.floor(e.position.x) .. "," .. math.floor(e.position.y) end end
local h = p.hub
local tank = {} for _, e in pairs(s.find_entities_filtered{name = "storage-tank"}) do for k, v in pairs(e.get_fluid_contents()) do tank[#tank + 1] = k:sub(10, 13) .. " " .. math.floor(v) end end
rcon.print(string.format("%.1f min d %.3f v %.0f hub %d rockets %d rails %d mags %d | railguns %s | %s | huge at %s | damaged %d %s | %s", game.tick / 3600, p.distance or 0, p.speed * 60, h.health, h.get_item_count("rocket"), h.get_item_count("railgun-ammo"),
  h.get_item_count("firearm-magazine"), table.concat(r, " "), serpent.line(near), table.concat(hugeat, "; "), dmg, table.concat(low, " "):sub(1, 200), table.concat(tank, " ")))

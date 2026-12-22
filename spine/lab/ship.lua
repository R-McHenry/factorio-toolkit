-- game --file lab/ship.lua NAME: where a ship is, how fast, what it holds of its rounds, and how much of it stands
local p for _, q in pairs(game.forces.player.platforms) do if q.name == ARGS.words[1] then p = q end end
if not p then rcon.print(string.format("%.3f h: no ship %s", game.tick / 216000, ARGS.words[1])) return end
local o = {}
if p.hub then for _, n in pairs{"rocket", "firearm-magazine", "uranium-rounds-magazine", "railgun-ammo", "carbon", "ice", "iron-plate", "explosives", "uranium-fuel-cell", "repair-pack"} do local c = p.hub.get_item_count(n) if c > 0 then o[#o + 1] = n .. " " .. c end end end
local s, hurt = p.surface, 0
for _, e in pairs(s.find_entities_filtered{force = "player"}) do if e.health and e.health < e.max_health then hurt = hurt + 1 end end
local c = p.schedule and p.schedule.records[p.schedule.current]
rcon.print(string.format("%.3f h: %s at %s for %s, speed %.0f, %.2f way, pieces %d hurt %d ghosts %d tiles %d | %s", game.tick / 216000, p.name, p.space_location and p.space_location.name or "way", c and c.station or "-",
  (p.speed or 0) * 60, p.distance or 0, #s.find_entities_filtered{force = "player"}, hurt, #s.find_entities_filtered{type = "entity-ghost"}, s.count_tiles_filtered{name = "space-platform-foundation"}, table.concat(o, " ")))

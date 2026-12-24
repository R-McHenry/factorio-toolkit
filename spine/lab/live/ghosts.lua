-- What a planet still waits for: its ghosts by kind, and how many of each its robots have.   ghosts.lua SURFACE
local s = game.surfaces[ARGS.words[1]]
local g = {}
for _, e in pairs(s.find_entities_filtered{type = "entity-ghost"}) do g[e.ghost_name] = (g[e.ghost_name] or 0) + 1 end
local tiles = s.count_entities_filtered{type = "tile-ghost"}
local ns = game.forces.player.logistic_networks[s.name] or {}
rcon.print(string.format("%.2f h  networks %d  tile ghosts %d", game.tick / 216000, #ns, tiles))
for n, c in pairs(g) do
  local have = {}
  for i, w in ipairs(ns) do have[#have + 1] = w.get_item_count(n) end
  rcon.print(n .. " " .. c .. " held " .. table.concat(have, "/"))
end
for i, w in ipairs(ns) do rcon.print("network " .. i .. ": builders " .. w.available_construction_robots .. "/" .. w.all_construction_robots .. " haulers " .. w.all_logistic_robots) end

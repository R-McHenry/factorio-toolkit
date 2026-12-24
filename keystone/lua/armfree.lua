-- the bench only: every ghost of a gun turret on SURFACE made real with N rounds. ARGS SURFACE N; without N: what each turret there still has
local w = ARGS.words local s = game.surfaces[w[1]] local n = 0
if w[2] then for _, g in pairs(s.find_entities_filtered{ghost_name = "gun-turret"}) do local _, e = g.silent_revive() if e then e.insert{name = "firearm-magazine", count = tonumber(w[2])} n = n + 1 end end
  for _, p in pairs(s.find_entities_filtered{name = "item-request-proxy"}) do p.destroy() end rcon.print(n .. " armed") return end
local c, h, m, o = 0, 0, 1e9, {} for _, e in pairs(s.find_entities_filtered{name = "gun-turret"}) do c = c + 1 h = h + e.health m = math.min(m, e.get_item_count("firearm-magazine")) end
for _, e in pairs(s.find_entities_filtered{force = "enemy", type = {"unit-spawner", "turret", "unit", "spider-unit"}}) do o[e.name] = (o[e.name] or 0) + 1 end
rcon.print(c .. " turrets, health " .. h .. ", least rounds " .. m .. "; foes " .. serpent.line(o))

-- game --file lab/units.lua [SURFACE]: where the enemy's units are (cells of 40), whether they are on a way, and where the spider stands
local s = game.surfaces[ARGS and ARGS.words[1] or "nauvis"] local u = {}
for _, e in pairs(s.find_entities_filtered{force = "enemy", type = {"unit", "spider-unit"}}) do
  local c = e.commandable local g = c and c.parent_group
  local k = math.floor(e.position.x / 40) * 40 .. "," .. math.floor(e.position.y / 40) * 40 .. (g and "g" or (c and c.has_command and "c" or ""))
  u[k] = (u[k] or 0) + 1 end
local o = {} for k, n in pairs(u) do o[#o + 1] = k .. ":" .. n end table.sort(o)
local w = {} for _, e in pairs(s.find_entities_filtered{type = "spider-vehicle"}) do local r = 0 for _, i in pairs(e.get_inventory(defines.inventory.spider_ammo).get_contents()) do r = r + i.count end
  w[#w + 1] = string.format("%.0f,%.0f hp %.0f rockets %d", e.position.x, e.position.y, e.health, r) end
rcon.print(string.format("%.3f h | spider %s | %s", game.tick / 216000, table.concat(w, "; "), table.concat(o, " ")))

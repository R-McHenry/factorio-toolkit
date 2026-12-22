-- the state of an outpost's machines. ARGS: surface, or surface x0 y0 x1 y1
local s = game.surfaces[ARGS.words[1]]
local st = {} for k, v in pairs(defines.entity_status) do st[v] = k end
local r = {}
local w = ARGS.words
local box = w[5] and {{tonumber(w[2]), tonumber(w[3])}, {tonumber(w[4]) + 1, tonumber(w[5]) + 1}} or nil
for _, e in pairs(s.find_entities_filtered{area = box, force = "player", type = {"lab", "assembling-machine", "mining-drill", "furnace", "generator", "rocket-silo", "offshore-pump", "agricultural-tower", "fusion-generator", "fusion-reactor"}}) do
  local rc = (e.type == "assembling-machine" or e.type == "furnace") and e.get_recipe()
  local k = e.name .. (rc and " " .. rc.name or "") .. ": " .. (st[e.status] or "?")
  r[k] = r[k] or {} table.insert(r[k], math.floor(e.position.x) .. "," .. math.floor(e.position.y))
end
for k, v in pairs(r) do rcon.print(k .. " " .. #v .. " @" .. table.concat(v, " ", 1, math.min(4, #v))) end
rcon.print(string.format("%.1f min; ghosts %d; packs %s", game.tick / 3600, s.count_entities_filtered{name = "entity-ghost"}, serpent.line((function() local o = {} for n, c in pairs(game.forces.player.get_item_production_statistics(s).input_counts) do if n:find("pack") or n:find("tungsten") or n == "carbon" or n == "calcite" or n:find("holmium") or n:find("bioflux") then o[n] = c end end return o end)())))
local c = {} for _, p in pairs(s.find_entities_filtered{type = "electric-pole"}) do c[p.electric_network_id] = (c[p.electric_network_id] or 0) + 1 end rcon.print("networks " .. serpent.line(c))

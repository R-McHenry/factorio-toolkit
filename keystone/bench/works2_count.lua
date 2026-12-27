-- the bench only, once a game minute: what is in the works' chests, what has been drawn from the supplies, power. ARGS: X,Y
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local goods = {"concrete", "engine-unit", "electric-engine-unit", "rocket-silo", "nuclear-reactor", "centrifuge", "heat-pipe", "heat-exchanger",
  "pump", "steel-chest", "steam-turbine", "pipe-to-ground", "offshore-pump", "fast-underground-belt", "fast-splitter", "long-handed-inserter",
  "arithmetic-combinator", "decider-combinator"}
local chests = s.find_entities_filtered{area = {{x, y}, {x + 201, y + 53}}, name = "passive-provider-chest"}
local out = {}
for _, g in ipairs(goods) do local n = 0 for _, c in pairs(chests) do n = n + c.get_item_count(g) end out[#out + 1] = g .. "=" .. n end
local ps, fs = F.get_item_production_statistics(s), F.get_fluid_production_statistics(s)
local used = {}
for _, i in ipairs({"iron-plate", "electronic-circuit", "copper-plate", "steel-plate", "advanced-circuit", "stone-brick", "iron-ore", "processing-unit"}) do used[#used + 1] = i .. "=" .. ps.get_output_count(i) end
for _, i in ipairs({"water", "lubricant"}) do used[#used + 1] = i .. "=" .. math.floor(fs.get_output_count(i)) end
local mw = 0
local p = s.find_entities_filtered{area = {{x, y}, {x + 201, y + 53}}, type = "electric-pole"}[1]
if p then local st = p.electric_network_statistics
  for nm in pairs(st.input_counts) do mw = mw + st.get_flow_count{name = nm, category = "input", precision_index = defines.flow_precision_index.one_minute, count = false} end end
local status = {} local name = {} for k, v in pairs(defines.entity_status) do name[v] = k end
for _, e in pairs(s.find_entities_filtered{area = {{x, y}, {x + 201, y + 53}}, type = "assembling-machine"}) do
  local k = name[e.status] or "?" status[k] = (status[k] or 0) + 1 end
local st = {} for k, v in pairs(status) do st[#st + 1] = k .. ":" .. v end table.sort(st)
rcon.print(string.format("tick=%d MW=%.2f %s | %s | %s", game.tick, mw * 60 / 1e6, table.concat(out, " "), table.concat(used, " "), table.concat(st, " ")))

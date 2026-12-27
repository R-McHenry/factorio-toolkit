-- the bench only: one line for a block. ARGS: NAME X,Y W H  -> tick, products finished by recipe, furnace statuses, input lanes
-- with two items, power drawn in the last minute.
local s = game.surfaces.nauvis
local name = ARGS.words[1]
local x, y = ARGS.words[2]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local w, h = tonumber(ARGS.words[3]), tonumber(ARGS.words[4])
local area = {{x, y}, {x + w, y + h}}
local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
local made, st = {}, {}
for _, e in pairs(s.find_entities_filtered{area = area, type = "furnace"}) do
  local r = e.get_recipe() or e.previous_recipe and e.previous_recipe.name
  local k = type(r) == "string" and r or r and (type(r.name) == "string" and r.name or r.name.name) or "none"
  made[k] = (made[k] or 0) + e.products_finished
  local t = sn[e.status] or "?" st[t] = (st[t] or 0) + 1
end
local mixed, held = 0, {}
for _, e in pairs(s.find_entities_filtered{area = area, type = {"transport-belt", "underground-belt", "splitter"}}) do
  for i = 1, e.get_max_transport_line_index() do
    local n = 0
    for _, c in pairs(e.get_transport_line(i).get_contents()) do n = n + 1 held[c.name] = (held[c.name] or 0) + c.count end
    if n > 1 then mixed = mixed + 1 end
  end
end
local out = {name, "tick " .. game.tick}
for k, v in pairs(made) do out[#out + 1] = k .. "=" .. v end
for k, v in pairs(st) do out[#out + 1] = k .. ":" .. v end
for k, v in pairs(held) do out[#out + 1] = "belt-" .. k .. "=" .. v end
out[#out + 1] = "mixed=" .. mixed
out[#out + 1] = "coal-used-all=" .. math.floor(game.forces.player.get_item_production_statistics(s).get_output_count("coal"))
local p = s.find_entities_filtered{area = area, type = "electric-pole"}[1]
if p then local es, t = p.electric_network_statistics, 0
  for nm in pairs(es.input_counts) do t = t + es.get_flow_count{name = nm, category = "input", precision_index = defines.flow_precision_index.one_minute, count = false} end
  out[#out + 1] = "kW=" .. math.floor(t * 60 / 1000) end
rcon.print(table.concat(out, " "))

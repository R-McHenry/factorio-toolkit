-- the bench only: totals made and used so far, what each kind of machine and hand is doing, how evenly the makers worked,
-- and the power drawn. ARGS: X,Y W H
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local area = {{x, y}, {x + tonumber(ARGS.words[2]), y + tonumber(ARGS.words[3])}}
local ps = F.get_item_production_statistics(s)
rcon.print(string.format("tick %d red %d cable %d | used copper %d green %d plastic %d", game.tick, ps.get_input_count("advanced-circuit"),
  ps.get_input_count("copper-cable"), ps.get_output_count("copper-plate"), ps.get_output_count("electronic-circuit"), ps.get_output_count("plastic-bar")))
local name = {} for k, v in pairs(defines.entity_status) do name[v] = k end
local n, made = {}, {}
for _, e in pairs(s.find_entities_filtered{area = area, type = {"assembling-machine", "inserter"}}) do
  local k = e.type == "assembling-machine" and e.get_recipe().name or e.name
  local st = k .. " " .. (name[e.status] or "-")
  n[st] = (n[st] or 0) + 1
  if e.type == "assembling-machine" then local m = made[k] or {1e9, 0, 0, 0}
    m[1] = math.min(m[1], e.products_finished) m[2] = math.max(m[2], e.products_finished) m[3] = m[3] + e.products_finished m[4] = m[4] + 1 made[k] = m end
end
local t = {} for k, v in pairs(n) do t[#t + 1] = k .. " " .. v end table.sort(t) rcon.print(table.concat(t, ", "))
for k, m in pairs(made) do rcon.print(string.format("  %s finished per machine: least %d most %d mean %.0f", k, m[1], m[2], m[3] / m[4])) end
local p = s.find_entities_filtered{area = area, type = "electric-pole"}[1]
if p then local st = p.electric_network_statistics local w = 0
  for nm in pairs(st.input_counts) do w = w + st.get_flow_count{name = nm, category = "input", precision_index = defines.flow_precision_index.one_minute, count = false} end
  rcon.print(string.format("power, last minute, MW %.2f", w * 60 / 1e6)) end

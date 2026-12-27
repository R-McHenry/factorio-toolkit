-- one reading of the district: items made so far, drills and furnaces by state, per strip and row
local s = game.surfaces.nauvis
local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
local out = {"tick " .. game.tick}
local st = game.forces.player.get_item_production_statistics(s)
for _, n in pairs({"iron-ore", "iron-plate", "steel-plate"}) do out[#out + 1] = n .. "=" .. st.get_input_count(n) end
out[#out + 1] = "coal-used=" .. st.get_output_count("coal")
local area = {{440, -105}, {580, -36}}
local strips, rows = {}, {}
local function row(y) for _, r in ipairs({{"a0", -97, -91}, {"a1", -89, -83}, {"a2", -82, -76}, {"b0", -75, -69}, {"b1", -68, -62}, {"c0", -61, -55}, {"c1", -54, -48}, {"c2", -47, -41}}) do
  if y >= r[2] and y < r[3] + 1 then return r[1] end end return "?" end
for _, e in pairs(s.find_entities_filtered{area = area, type = {"mining-drill", "furnace"}}) do
  local t, k = strips, nil
  if e.type == "mining-drill" then k = row(e.position.y) else t = rows k = e.position.y < -80 and "pa" or e.position.y < -65 and "pb" or "st" end
  t[k] = t[k] or {} local u = sn[e.status] or "?" t[k][u] = (t[k][u] or 0) + 1
end
local function show(t) local keys = {} for k in pairs(t) do keys[#keys + 1] = k end table.sort(keys)
  for _, k in ipairs(keys) do local p = {} for u, n in pairs(t[k]) do p[#p + 1] = u .. " " .. n end table.sort(p) out[#out + 1] = k .. "[" .. table.concat(p, ", ") .. "]" end end
show(strips) show(rows)
local i = s.find_entities_filtered{name = "electric-energy-interface", area = area}[1]
local pole = s.find_entities_filtered{type = "electric-pole", area = area, limit = 1}[1]
if pole then
  local es = pole.electric_network_statistics
  local mw = 0
  for n, _ in pairs(es.input_counts) do mw = mw + es.get_flow_count{name = n, category = "input", precision_index = defines.flow_precision_index.one_minute} end
  out[#out + 1] = string.format("draw=%.1fMW", mw * 60 / 1e6)
end
local ore = 0 for _, e in pairs(s.find_entities_filtered{area = area, type = "resource"}) do ore = ore + e.amount end
out[#out + 1] = "ore-left=" .. ore
rcon.print(table.concat(out, " "))

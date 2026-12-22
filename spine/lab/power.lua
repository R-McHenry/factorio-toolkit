-- game --file lab/power.lua [SURFACE]: every electric network: what gives, what is used and wanted, over the last minute; reactors' heat
local s = game.surfaces[ARGS and ARGS.words[1] or "nauvis"] local seen = {} local P = defines.flow_precision_index.one_minute
for _, p in pairs(s.find_entities_filtered{type = "electric-pole"}) do local id = p.electric_network_id
  if not seen[id] then seen[id] = true
    local st, o, u = p.electric_network_statistics, {}, {}
    for k in pairs(st.output_counts) do o[#o + 1] = string.format("%s %.1f", k, st.get_flow_count{name = k, category = "output", precision_index = P} * 60 / 1e6) end
    for k in pairs(st.input_counts) do u[#u + 1] = {k, st.get_flow_count{name = k, category = "input", precision_index = P} * 60 / 1e6} end
    table.sort(u, function(a, b) return a[2] > b[2] end)
    local t, q = 0, {} for i, v in ipairs(u) do t = t + v[2] if i <= 8 then q[#q + 1] = string.format("%s %.1f", v[1], v[2]) end end
    if #u > 0 or #o > 0 then rcon.print(string.format("net %d at %d,%d gives %s MW | uses %.1f: %s", id, p.position.x, p.position.y, table.concat(o, ", "), t, table.concat(q, ", "))) end
  end end
for _, r in pairs(s.find_entities_filtered{type = "reactor"}) do rcon.print(string.format("%s %d,%d %.0f deg, fuel %d", r.name, r.position.x, r.position.y, r.temperature, r.get_fuel_inventory().get_item_count())) end

-- test means only, after the paste: wire the free power's poles to the district's. ARGS: none
local s = game.surfaces.nauvis
local ps = s.find_entities_filtered{area = {{439, -175}, {462, -166}}, type = "electric-pole"}
table.sort(ps, function(a, b) return a.position.x < b.position.x end)
for i = 2, #ps do
  ps[i - 1].get_wire_connector(defines.wire_connector_id.pole_copper, true).connect_to(ps[i].get_wire_connector(defines.wire_connector_id.pole_copper, true))
end
local ids = {}
for _, p in ipairs(ps) do ids[#ids + 1] = p.position.x .. "," .. p.position.y .. ":" .. (p.electric_network_id or 0) end
rcon.print(table.concat(ids, " "))

-- the bench only: the block's poles and how many of the block's poles each is wired to; machines without power. ARGS: X,Y W H
local s = game.surfaces.nauvis
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local area = {{x, y}, {x + tonumber(ARGS.words[2]), y + tonumber(ARGS.words[3])}}
local poles, mine, links, nets = s.find_entities_filtered{area = area, type = "electric-pole"}, {}, {}, {}
for _, e in pairs(poles) do mine[e.unit_number] = true end
for _, e in pairs(poles) do
  nets[e.electric_network_id or 0] = true
  for _, c in pairs(e.get_wire_connector(defines.wire_connector_id.pole_copper, true).connections) do
    local o = c.target.owner
    if o.type == "electric-pole" and mine[o.unit_number] and e.unit_number < o.unit_number then links[#links + 1] = e.unit_number .. "-" .. o.unit_number end
  end
end
local n = 0 for _ in pairs(nets) do n = n + 1 end
table.sort(links)
rcon.print("poles " .. #poles .. " wires " .. #links .. " networks " .. n)
rcon.print(table.concat(links, " "))

-- the bench only: every copper wire between two poles of the block (the bench's own poles left out). ARGS: X,Y W H
local s = game.surfaces.nauvis
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local area = {{x, y}, {x + tonumber(ARGS.words[2]), y + tonumber(ARGS.words[3])}}
local mine, t = {}, {}
for _, e in pairs(s.find_entities_filtered{area = area, type = "electric-pole"}) do if e.position.x > x + 3 or e.position.y ~= y + 5.5 then mine[e.unit_number] = true end end
for _, e in pairs(s.find_entities_filtered{area = area, type = "electric-pole"}) do
  if mine[e.unit_number] then
    for _, c in pairs(e.get_wire_connector(defines.wire_connector_id.pole_copper, true).connections) do
      local o = c.target.owner
      if o.type == "electric-pole" and mine[o.unit_number] and e.unit_number < o.unit_number then t[#t + 1] = e.unit_number .. "-" .. o.unit_number end
    end
  end
end
table.sort(t) rcon.print(table.concat(t, "\n"))

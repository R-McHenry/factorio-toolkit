-- what lies on a surface's belts in a box: ARGS surface x0 y0 x1 y1
local w = ARGS.words
local c = {}
for _, b in pairs(game.surfaces[w[1]].find_entities_filtered{type = {"transport-belt", "underground-belt", "splitter"}, area = {{tonumber(w[2]), tonumber(w[3])}, {tonumber(w[4]) + 1, tonumber(w[5]) + 1}}}) do
  for i = 1, b.get_max_transport_line_index() do for _, x in pairs(b.get_transport_line(i).get_contents()) do c[x.name] = (c[x.name] or 0) + x.count end end
end
rcon.print(serpent.line(c))

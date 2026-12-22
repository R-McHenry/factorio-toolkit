-- trees by 16-cell squares over an area: X0 Y0 X1 Y1
local w = ARGS.words
local s, out = game.surfaces[1], {}
for y = tonumber(w[2]), tonumber(w[4]), 16 do
  local r = {}
  for x = tonumber(w[1]), tonumber(w[3]), 16 do
    r[#r + 1] = s.count_entities_filtered{type = "tree", area = {{x, y}, {x + 16, y + 16}}}
  end
  out[#out + 1] = y .. ": " .. table.concat(r, " ")
end
rcon.print(table.concat(out, "\n"))

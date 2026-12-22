-- a planet's ground as characters, one a STEP cells: Y and J the fertile soils, ~ water, w wetland, # cliff, S nest, . dry. ARGS: surface x0 y0 x1 y1 step
local a = ARGS.words
local s = game.surfaces[a[1]]
local x0, y0, x1, y1, d = tonumber(a[2]), tonumber(a[3]), tonumber(a[4]), tonumber(a[5]), tonumber(a[6])
for y = y0, y1, d do
  local r = {}
  for x = x0, x1, d do
    local n = {}
    for i = 0, d - 1, math.max(1, math.floor(d / 3)) do for j = 0, d - 1, math.max(1, math.floor(d / 3)) do
      local t = s.get_tile(x + i, y + j)
      local k = not t.valid and "?" or t.name:find("yumako%-soil") and "Y" or t.name:find("jellynut%-soil") and "J" or t.name:find("deep") and "~" or t.name == "wetland-yumako" and "y" or t.name == "wetland-jellynut" and "j" or t.name:find("wetland") and "w" or "."
      n[k] = (n[k] or 0) + 1
    end end
    local best, b = ".", 0
    for k, v in pairs(n) do if v > b then best, b = k, v end end
    if n.Y then best = "Y" elseif n.J then best = "J" end
    if s.count_entities_filtered{type = "cliff", area = {{x, y}, {x + d, y + d}}, limit = 1} > 0 then best = "#" end
    if s.count_entities_filtered{type = "unit-spawner", area = {{x, y}, {x + d, y + d}}, limit = 1} > 0 then best = "S" end
    r[#r + 1] = best
  end
  rcon.print(string.format("%5d %s", y, table.concat(r)))
end

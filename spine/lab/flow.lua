-- flow.lua SURFACE ITEM X0,Y0,X1,Y1: belts that hold the item, a row each eight tiles: how full, and whether they move
local w = ARGS.words
local s = game.surfaces[w[1]]
local a = {} for n in w[3]:gmatch("-?%d+") do a[#a + 1] = tonumber(n) end
local rows = {}
for _, e in pairs(s.find_entities_filtered{area = {{a[1], a[2]}, {a[3], a[4]}}, type = {"transport-belt", "underground-belt", "splitter"}}) do
  local n, other = 0, 0
  for i = 1, e.get_max_transport_line_index() do for _, it in pairs(e.get_transport_line(i).get_contents()) do if it.name == w[2] then n = n + it.count else other = other + it.count end end end
  if n > 0 then
    local k = string.format("%d,%d", math.floor(e.position.x / 16) * 16, math.floor(e.position.y / 16) * 16)
    local r = rows[k] or {0, 0, 0} r[1] = r[1] + 1 r[2] = r[2] + n r[3] = r[3] + other rows[k] = r
  end
end
local t = {} for k, r in pairs(rows) do t[#t + 1] = string.format("%s: %d belts, %.1f each", k, r[1], r[2] / r[1]) end
table.sort(t) rcon.print(table.concat(t, " | "))

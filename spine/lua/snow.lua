-- a map of Aquilo: ARGS surface x0 y0 x1 y1 step; . snow (stands anything) i ice (chests, poles, solar; machines on concrete)
-- ~ ocean, letters = wells: C crude, L lithium brine, F fluorine; # iceberg or cliff;
-- c l f % the same on ice
local w = ARGS.words
local s, x0, y0, x1, y1, st = game.surfaces[w[1]], tonumber(w[2]), tonumber(w[3]), tonumber(w[4]), tonumber(w[5]), tonumber(w[6])
local mark = {}
for _, r in pairs(s.find_entities_filtered{type = "resource", area = {{x0, y0}, {x1 + 1, y1 + 1}}}) do
  mark[math.floor((r.position.x - x0) / st) .. "," .. math.floor((r.position.y - y0) / st)] = r.name:sub(1, 1):upper()
end
for _, r in pairs(s.find_entities_filtered{type = {"simple-entity", "cliff"}, area = {{x0, y0}, {x1 + 1, y1 + 1}}}) do
  local k = math.floor((r.position.x - x0) / st) .. "," .. math.floor((r.position.y - y0) / st)
  mark[k] = mark[k] or "#"
end
for y = y0, y1, st do
  local l = {}
  for x = x0, x1, st do
    local n = s.get_double_hidden_tile{x, y} or s.get_hidden_tile{x, y} or s.get_tile(x, y).name      -- the ground under what is laid
    local m, g = mark[(x - x0) / st .. "," .. (y - y0) / st], (n:find("^snow") or n:find("^dust")) and "." or n:find("^ice") and n ~= "ice-platform" and "i" or "~"
    l[#l + 1] = m and (g == "i" and (m == "#" and "%" or m:lower()) or m) or g
  end
  rcon.print(string.format("%5d %s", y, table.concat(l)))
end

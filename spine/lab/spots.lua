-- the best places for the spider to clear: ARGS SURFACE X,Y RADIUS NAME ...: the spots with most of NAME within RADIUS, nearest to X,Y first
local w = ARGS.words local s = game.surfaces[w[1]] local x0, y0 = w[2]:match("^(-?%d+),(-?%d+)$") local r = tonumber(w[3])
for i = 4, #w do
  local all = s.find_entities_filtered{name = w[i], position = {x0, y0}, radius = 200}
  local best = {}
  for _, e in pairs(all) do local n = s.count_entities_filtered{name = w[i], position = e.position, radius = r}
    best[#best + 1] = {n, math.floor(e.position.x), math.floor(e.position.y), math.floor(math.sqrt((e.position.x - x0) ^ 2 + (e.position.y - y0) ^ 2))} end
  table.sort(best, function(a, b) return a[1] * 40 / (40 + a[4]) > b[1] * 40 / (40 + b[4]) end)
  local o, seen = {}, {}
  for _, b in ipairs(best) do local ok = true for _, q in ipairs(seen) do if math.abs(q[2] - b[2]) + math.abs(q[3] - b[3]) < 2 * r then ok = false end end
    if ok then seen[#seen + 1] = b o[#o + 1] = b[1] .. " at " .. b[2] .. "," .. b[3] .. " (" .. b[4] .. " away)" end if #o == 6 then break end end
  rcon.print(w[i] .. ": " .. table.concat(o, "; "))
end

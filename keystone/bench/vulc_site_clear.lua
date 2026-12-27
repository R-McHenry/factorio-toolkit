-- the bench only: take away the loose rocks and chimneys under the pieces to be pasted (robots would do it).
-- ARGS: cells "x,y;x,y;..."  -> what they would have given
local s = game.planets.vulcanus.surface
local n, got = 0, {}
for x, y in ARGS.words[1]:gmatch("(-?%d+),(-?%d+)") do
  x, y = tonumber(x), tonumber(y)
  for _, e in pairs(s.find_entities_filtered{area = {{x + 0.1, y + 0.1}, {x + 0.9, y + 0.9}}, type = {"simple-entity", "tree"}}) do
    if e.valid then local m = e.prototype.mineable_properties
      for _, p in pairs(m and m.products or {}) do got[p.name] = (got[p.name] or 0) + (p.amount or (p.amount_min + p.amount_max) / 2) end
      e.destroy() n = n + 1 end end
end
local o = {} for k, v in pairs(got) do o[#o + 1] = k .. " " .. math.floor(v) end
rcon.print("cleared " .. n .. " rocks and chimneys: " .. table.concat(o, ", "))

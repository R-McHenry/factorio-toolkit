-- The deconstruction planner drawn round a spot with a filter in it, for the robots there: wild plants, rocks, things on the ground.
-- ARGS SURFACE X,Y NAME... [radius=R] [most=N]     item-on-ground is what lies about
local w, kv = ARGS.words, ARGS.kv
local s, f = game.surfaces[w[1]], game.forces.player
local x, y = w[2]:match("^(-?%d+),(-?%d+)$")
local o = {}
for i = 3, #w do
  local n = 0
  for _, e in pairs(s.find_entities_filtered{name = w[i], position = {tonumber(x), tonumber(y)}, radius = tonumber(kv.radius or 18)}) do
    if n < tonumber(kv.most or 1000) and not e.to_be_deconstructed() and e.order_deconstruction(f) then n = n + 1 end
  end
  o[#o + 1] = w[i] .. " " .. n
end
rcon.print("ordered: " .. table.concat(o, ", "))

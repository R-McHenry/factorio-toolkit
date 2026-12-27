-- the bench only: power for a design: an endless source and a line of poles from it. ARGS: X,Y (the source) X,Y ... (poles)
local s, F = game.surfaces.nauvis, game.forces.player
local function xy(w) local x, y = w:match("(-?%d+),(-?%d+)") return tonumber(x), tonumber(y) end
local x, y = xy(ARGS.words[1])
assert(s.create_entity{name = "electric-energy-interface", position = {x + 1, y + 1}, force = F})
local n = 0
for i = 2, #ARGS.words do local px, py = xy(ARGS.words[i])
  if s.create_entity{name = "medium-electric-pole", position = {px + 0.5, py + 0.5}, force = F} then n = n + 1 end end
rcon.print("poles " .. n)

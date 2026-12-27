-- the bench only: a pipe from the cell west of one west-edge port, four west, down, and east to the cell west of another.
local s, F = game.surfaces.nauvis, game.forces.player
local x, y1 = ARGS.words[1]:match("(-?%d+),(-?%d+)") local _, y2 = ARGS.words[2]:match("(-?%d+),(-?%d+)")
x, y1, y2 = tonumber(x), tonumber(y1), tonumber(y2)
local function p(a, b) assert(s.create_entity{name = "pipe", position = {a + 0.5, b + 0.5}, force = F}) end
for a = x - 12, x - 1 do p(a, y1) p(a, y2) end
for b = y1 + 1, y2 - 1 do p(x - 12, b) end
rcon.print("joined")

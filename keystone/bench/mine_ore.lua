-- the bench only: a patch of ore with a finite amount. ARGS: ITEM X,Y W H AMOUNT [AMOUNT_EAST]
-- with AMOUNT_EAST the amount a cell runs evenly from AMOUNT at the west edge to AMOUNT_EAST at the east edge.
local s = game.surfaces.nauvis
local item = ARGS.words[1]
local x, y = ARGS.words[2]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local w, h, a = tonumber(ARGS.words[3]), tonumber(ARGS.words[4]), tonumber(ARGS.words[5])
local b = tonumber(ARGS.words[6]) or a
local total = 0
for i = 0, w - 1 do
  local n = math.floor(a + (b - a) * i / math.max(w - 1, 1) + 0.5)
  for j = 0, h - 1 do s.create_entity{name = item, amount = n, position = {x + i + 0.5, y + j + 0.5}} total = total + n end
end
rcon.print(item .. " " .. total)

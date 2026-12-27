-- the bench only: ARGS: X,Y  open DY | close DY (the drain west of the port at row DY)  | half DY RATE | full DY (the crude source)
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local mode, py = ARGS.words[2], y + tonumber(ARGS.words[3])
local pos = {x - 0.5, py + 0.5}
local e = s.find_entities_filtered{position = pos}[1]
if mode == "close" then e.destroy()
elseif mode == "open" then if not e then assert(s.create_entity{name = "infinity-pipe", position = pos, force = F}) end
elseif mode == "half" then
  -- a pumpjack on a well of RATE a second (30,000 of yield each), piped to the port
  e.destroy()
  for k = 0, 2 do assert(s.create_entity{name = "pipe", position = {x - 0.5 - k, py + 0.5}, force = F}) end
  local c = {x - 4.5, py - 0.5}
  assert(s.create_entity{name = "crude-oil", position = c, amount = tonumber(ARGS.words[4]) * 30000})
  assert(s.create_entity{name = "pumpjack", position = c, direction = defines.direction.east, force = F})
else
  for _, o in pairs(s.find_entities_filtered{area = {{x - 6, py - 2}, {x, py + 1}}, name = {"pipe", "pumpjack", "crude-oil"}}) do o.destroy() end
  local p = assert(s.create_entity{name = "infinity-pipe", position = pos, force = F})
  p.set_infinity_pipe_filter{name = "crude-oil", percentage = 1, mode = "at-least"}
end
rcon.print(mode .. " " .. ARGS.words[3] .. " done")

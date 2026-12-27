-- the bench only: endless chests onto the west-edge inputs, a drain that takes the whole output, and power.
-- ARGS: X,Y  in:ITEM@DY ...  out:DY ...   (DY is the port's row in the module laid at X,Y; all on its west edge)
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
F.technologies["steel-processing"].researched = true
for i = 2, #ARGS.words do
  local kind, rest = ARGS.words[i]:match("^(%a+):(.+)$")
  local item, dy
  if kind == "in" then item, dy = rest:match("^([%w-]+)@(%d+)$") else dy = rest end
  local py, input = y + tonumber(dy), kind == "in"
  local b, l = "fast-transport-belt", "fast-loader"
  if not input then b, l = "express-transport-belt", "express-loader" end
  for k = 1, 3 do assert(s.create_entity{name = b, position = {x - k + 0.5, py + 0.5}, direction = input and 4 or 12, force = F}) end
  local e = s.create_entity{name = l, position = {x - 4, py + 0.5}, direction = input and 4 or 12, force = F, type = input and "output" or "input"}
  local c = s.create_entity{name = "infinity-chest", position = {x - 5.5, py + 0.5}, force = F}
  if input then c.set_infinity_container_filter(1, {name = item, count = 100, mode = "at-least"}) else c.remove_unfiltered_items = true end
  rcon.print(ARGS.words[i] .. " " .. tostring(e ~= nil and e.valid and c.valid))
end
assert(s.create_entity{name = "electric-energy-interface", position = {x - 10, y + 6}, force = F})
for _, dx in pairs({-8, -3}) do assert(s.create_entity{name = "medium-electric-pole", position = {x + dx + 0.5, y + 6.5}, force = F}) end

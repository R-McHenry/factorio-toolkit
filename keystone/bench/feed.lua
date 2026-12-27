-- the bench only: full belts from endless chests onto the west-edge inputs, a drain that takes all of the output, and power.
-- ARGS: X,Y LOADER  in:ITEM@DX,DY ... out:DX,DY ...   (DX,DY is the port's cell in the module laid at X,Y; all on its west edge)
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local loader = ARGS.words[2]
local belt = ({["fast-loader"] = "fast-transport-belt", ["express-loader"] = "express-transport-belt"})[loader]
for i = 3, #ARGS.words do
  local kind, rest = ARGS.words[i]:match("^(%a+):(.+)$")
  local item, dx, dy
  if kind == "in" then item, dx, dy = rest:match("^([%w-]+)@(-?%d+),(-?%d+)$") else dx, dy = rest:match("^(-?%d+),(-?%d+)$") end
  local px, py = x + tonumber(dx), y + tonumber(dy)
  local b, l = belt, loader
  if kind == "out" then b, l = "express-transport-belt", "express-loader" end
  for k = 1, 3 do assert(s.create_entity{name = b, position = {px - k + 0.5, py + 0.5}, direction = kind == "in" and 4 or 12, force = F}) end
  local e = s.create_entity{name = l, position = {px - 4, py + 0.5}, direction = kind == "in" and 4 or 12, force = F, type = kind == "in" and "output" or "input"}
  local c = s.create_entity{name = "infinity-chest", position = {px - 5.5, py + 0.5}, force = F}
  if kind == "in" then c.set_infinity_container_filter(1, {name = item, count = 100, mode = "at-least"}) else c.remove_unfiltered_items = true end
  rcon.print(ARGS.words[i] .. " " .. tostring(e ~= nil and e.valid))
end
local ei = s.create_entity{name = "electric-energy-interface", position = {x - 10, y + 3}, force = F}
for _, p in pairs({{-8, 3}, {-3, 3}}) do s.create_entity{name = "medium-electric-pole", position = {x + p[1] + 0.5, y + p[2] + 0.5}, force = F} end
rcon.print("interface " .. tostring(ei ~= nil))

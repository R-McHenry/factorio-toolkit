-- the bench only: full belts from endless chests onto the west-edge inputs, a drain that takes all of the output, and power.
-- ARGS: X,Y LOADER  in:ITEM@DX,DY ... out:DX,DY ...   (DX,DY is the port's cell in the module laid at X,Y; all on its west edge)
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local loader = ARGS.words[2]
F.technologies["advanced-circuit"].researched = true -- the recipe; no bonus research
local belt = ({["fast-loader"] = "fast-transport-belt", ["express-loader"] = "express-transport-belt"})[loader]
for i = 3, #ARGS.words do
  local kind, rest = ARGS.words[i]:match("^(%a+):(.+)$")
  local item, dx, dy, mode
  if kind == "in" then item, dx, dy, mode = rest:match("^([%w-]+)@(-?%d+),(-?%d+):?(%w*)$") else dx, dy = rest:match("^(-?%d+),(-?%d+)$") end
  local px, py = x + tonumber(dx), y + tonumber(dy)
  local b, l = belt, loader
  if kind == "out" then b, l = "express-transport-belt", "express-loader" end
  if mode == "half" then b, l = "transport-belt", "loader" end -- 15 a second on both lanes: half of a fast belt
  local ent = function(t) t.force = F local e = s.create_entity(t) assert(e, t.name) return e end
  local chest = function(cx, cy)
    local c = ent{name = "infinity-chest", position = {cx, cy}}
    if kind == "in" then c.set_infinity_container_filter(1, {name = item, count = 100, mode = "at-least"}) else c.remove_unfiltered_items = true end
  end
  if mode == "N" or mode == "S" then
    -- one lane only: a belt from the north (N) or south (S) side-loads the port's belt, which has an empty stub behind it
    for k = 1, 10 do ent{name = b, position = {px - k + 0.5, py + 0.5}, direction = 4} end
    local sign = mode == "N" and -1 or 1
    local d = mode == "N" and 8 or 0
    for k = 1, 2 do ent{name = b, position = {px - 8.5, py + sign * k + 0.5}, direction = d} end
    ent{name = l, position = {px - 8.5, py + (mode == "N" and -3 or 4)}, direction = d, type = "output"}
    chest(px - 8.5, py + (mode == "N" and -4.5 or 5.5))
  else
    for k = 1, 3 do ent{name = b, position = {px - k + 0.5, py + 0.5}, direction = kind == "in" and 4 or 12} end
    ent{name = l, position = {px - 4, py + 0.5}, direction = kind == "in" and 4 or 12, type = kind == "in" and "output" or "input"}
    chest(px - 5.5, py + 0.5)
  end
  rcon.print(ARGS.words[i] .. " ok")
end
local ei = s.create_entity{name = "electric-energy-interface", position = {x - 14, y + 3}, force = F}
for _, p in pairs({{-12, 3}, {-7, 3}, {-3, 3}, {1, 5}}) do s.create_entity{name = "medium-electric-pole", position = {x + p[1] + 0.5, y + p[2] + 0.5}, force = F} end
rcon.print("interface " .. tostring(ei ~= nil))

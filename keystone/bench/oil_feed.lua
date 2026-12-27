-- the bench only: endless crude, water, gas and coal, endless drains, power. ARGS: X,Y  fluid:NAME@DX,DY  drain:DX,DY  coal:DY  out:DY
-- (DX,DY is the port's cell in the module laid at X,Y: all ports are on its west edge, so the thing stands one cell west)
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name) return e end
for i = 2, #ARGS.words do
  local kind, rest = ARGS.words[i]:match("^(%a+):(.+)$")
  if kind == "fluid" or kind == "drain" then
    local name, dx, dy
    if kind == "fluid" then name, dx, dy = rest:match("^([%w-]+)@(-?%d+),(-?%d+)$") else dx, dy = rest:match("^(-?%d+),(-?%d+)$") end
    local e = ent{name = "infinity-pipe", position = {x + tonumber(dx) - 0.5, y + tonumber(dy) + 0.5}}
    if kind == "fluid" then e.set_infinity_pipe_filter{name = name, percentage = 1, mode = "at-least"} else e.set_infinity_pipe_filter(nil) end
  else
    local py, input = y + tonumber(rest), kind == "coal"
    local b, l = "fast-transport-belt", "fast-loader"
    if not input then b, l = "express-transport-belt", "express-loader" end
    for k = 1, 3 do ent{name = b, position = {x - k + 0.5, py + 0.5}, direction = input and 4 or 12} end
    ent{name = l, position = {x - 4, py + 0.5}, direction = input and 4 or 12, type = input and "output" or "input"}
    local c = ent{name = "infinity-chest", position = {x - 5.5, py + 0.5}}
    if input then c.set_infinity_container_filter(1, {name = "coal", count = 100, mode = "at-least"}) else c.remove_unfiltered_items = true end
  end
end
ent{name = "electric-energy-interface", position = {x - 8, y + 2}}
for _, p in pairs({{-7, 4}, {-2, 3}, {-2, 9}, {-2, 15}}) do ent{name = "medium-electric-pole", position = {x + p[1] + 0.5, y + p[2] + 0.5}} end
rcon.print("fed " .. ARGS.words[1])

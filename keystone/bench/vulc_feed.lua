-- the bench only. ARGS: TAG then any of  belt:ITEM@X,Y  out:-@X,Y  pipe:FLUID@X,Y  drain:FLUID@X,Y  power:X,Y  load:X,Y,KW  res:NAME@X,Y,W,H
-- (X,Y is the port cell on a block's west edge: the thing stands west of it.) Everything here is given free.
local s, F = game.planets.vulcanus.surface, game.forces.player
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name .. " " .. t.position[1] .. "," .. t.position[2]) return e end
for i = 2, #ARGS.words do
  local kind, rest = ARGS.words[i]:match("^(%a+):(.+)$")
  local item, at = rest:match("^([%a-]*)@?(.*)$")
  local x, y, w, h = at:match("^(-?%d+),(-?%d+),?(%d*),?(%d*)$")
  if not x then x, y, w = rest:match("^(-?%d+),(-?%d+),?(%d*)$") item = nil end
  x, y = tonumber(x), tonumber(y)
  if kind == "power" then
    local e = ent{name = "electric-energy-interface", position = {x - 7, y}} ent{name = "medium-electric-pole", position = {x - 4.5, y + 0.5}}
  elseif kind == "load" then
    local e = ent{name = "electric-energy-interface", position = {x, y}} e.power_production = 0 e.power_usage = tonumber(w) * 1000 / 60 e.electric_buffer_size = tonumber(w) * 1000
  elseif kind == "res" then
    for i = x, x + tonumber(w) - 1 do for j = y, y + tonumber(h) - 1 do s.create_entity{name = item, position = {i + 0.5, j + 0.5}, amount = 1000000} end end
  elseif kind == "pipe" then
    ent{name = "infinity-pipe", position = {x - 0.5, y + 0.5}}.set_infinity_pipe_filter{name = item, percentage = 1, mode = "at-least", temperature = item == "steam" and 500 or nil}
  elseif kind == "drain" then
    ent{name = "infinity-pipe", position = {x - 0.5, y + 0.5}}.set_infinity_pipe_filter{name = item, percentage = 0, mode = "at-most"}
  else
    local input = kind == "belt"
    local d = input and 4 or 12
    for k = 1, 2 do ent{name = "fast-transport-belt", position = {x - k + 0.5, y + 0.5}, direction = d} end
    ent{name = "fast-loader", position = {x - 3, y + 0.5}, direction = d, type = input and "output" or "input"}
    local c = ent{name = "infinity-chest", position = {x - 4.5, y + 0.5}}
    if not input then c.remove_unfiltered_items = true end
    if input then c.set_infinity_container_filter(1, {name = item, count = 100, mode = "at-least"}) end
  end
end
rcon.print("fed " .. ARGS.words[1])

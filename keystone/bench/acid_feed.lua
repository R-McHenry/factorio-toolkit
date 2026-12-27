-- the bench only (acid, battery, robots): feeds and drains. ARGS: TAG then any of  belt:ITEM@X,Y  pipe:FLUID@X,Y  drain:FLUID@X,Y  out:-@X,Y
-- (X,Y is the port cell, on a block's west edge: the thing stands west of it), power:X,Y  port:X,Y (a roboport)  link:acid|batt|lube
local s, F = game.surfaces.nauvis, game.forces.player
for _, t in pairs({"oil-gathering", "oil-processing", "advanced-oil-processing", "sulfur-processing", "fluid-handling", "lubricant", "battery", "advanced-circuit", "electric-engine", "robotics", "construction-robotics", "logistic-robotics", "engine", "logistic-system"}) do
  if F.technologies[t] then F.technologies[t].researched = true end end
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name .. " " .. t.position[1] .. "," .. t.position[2]) return e end
for i = 2, #ARGS.words do
  local kind, rest = ARGS.words[i]:match("^(%a+):(.+)$")
  local item, at = rest:match("^([%w-]*)@(.*)$")
  local xs, ys = (at or rest):match("^(-?%d+),(-?%d+)$")
  local x, y = tonumber(xs), tonumber(ys)
  if kind == "power" then
    ent{name = "electric-energy-interface", position = {x - 11, y + 4}}
    for _, p in pairs({{-10, 4}, {-6, 4}, {-2, 3}, {-2, 9}, {-2, 14}}) do ent{name = "medium-electric-pole", position = {x + p[1] + 0.5, y + p[2] + 0.5}} end
  elseif kind == "port" then local r = ent{name = "roboport", position = {x, y}} r.energy = 1e8
    for _, dy in pairs({-8, -1}) do ent{name = "medium-electric-pole", position = {x - 0.5, y + dy + 0.5}} end
  elseif kind == "pipe" then
    ent{name = "infinity-pipe", position = {x - 0.5, y + 0.5}}.set_infinity_pipe_filter{name = item, percentage = 1, mode = "at-least"}
  elseif kind == "drain" then
    ent{name = "infinity-pipe", position = {x - 0.5, y + 0.5}}.set_infinity_pipe_filter{name = item, percentage = 0, mode = "at-most"}
  else
    local input = kind == "belt"
    local d = input and 4 or 12
    for k = 1, 3 do ent{name = "fast-transport-belt", position = {x - k + 0.5, y + 0.5}, direction = d} end
    ent{name = "fast-loader", position = {x - 4, y + 0.5}, direction = d, type = input and "output" or "input"}
    local c = ent{name = "infinity-chest", position = {x - 5.5, y + 0.5}}
    if input then c.set_infinity_container_filter(1, {name = item, count = 100, mode = "at-least"}) else c.remove_unfiltered_items = true end
  end
end
rcon.print("fed " .. ARGS.words[1])

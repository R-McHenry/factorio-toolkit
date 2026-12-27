-- the bench only. ARGS: then any of  in:ITEM@X,Y:D  (an endless belt of ITEM ending at the cell next to port X,Y, coming from side D: N or W)
-- out:-@X,Y  (the port's belt runs west into a steel chest, emptied by fulg_stat)  power:X,Y  rod:X,Y  Everything given free.
local s, F = game.planets.fulgora.surface, game.forces.player
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name .. " " .. t.position[1] .. "," .. t.position[2]) return e end
for i = 1, #ARGS.words do
  local kind, rest = ARGS.words[i]:match("^(%a+):(.+)$")
  local item, x, y, d = rest:match("^([%a-]+)@(-?%d+),(-?%d+):?(%a*)$")
  if not x then x, y = rest:match("^(-?%d+),(-?%d+)$") end
  x, y = tonumber(x), tonumber(y)
  if kind == "power" then
    ent{name = "electric-energy-interface", position = {x, y}} ent{name = "substation", position = {x + 3, y}} ent{name = "lightning-rod", position = {x + 0.5, y + 3.5}} ent{name = "lightning-rod", position = {x + 6.5, y + 0.5}}
  elseif kind == "pipe" then
    ent{name = "infinity-pipe", position = {x + 1.5, y + 0.5}}.set_infinity_pipe_filter{name = item, percentage = 1, mode = "at-least"}
  elseif kind == "rod" then ent{name = "lightning-rod", position = {x + 0.5, y + 0.5}}
  elseif kind == "in" then
    if d == "E" then
      for k = 1, 2 do ent{name = "fast-transport-belt", position = {x + k + 0.5, y + 0.5}, direction = 12} end
      ent{name = "fast-loader", position = {x + 4, y + 0.5}, direction = 12, type = "output"}
      ent{name = "infinity-chest", position = {x + 5.5, y + 0.5}}.set_infinity_container_filter(1, {name = item, count = 200, mode = "at-least"})
    elseif d == "N" then
      for k = 1, 2 do ent{name = "fast-transport-belt", position = {x + 0.5, y - k + 0.5}, direction = 8} end
      ent{name = "fast-loader", position = {x + 0.5, y - 3}, direction = 8, type = "output"}
      ent{name = "infinity-chest", position = {x + 0.5, y - 4.5}}.set_infinity_container_filter(1, {name = item, count = 200, mode = "at-least"})
    else
      for k = 1, 2 do ent{name = "fast-transport-belt", position = {x - k + 0.5, y + 0.5}, direction = 4} end
      ent{name = "fast-loader", position = {x - 3, y + 0.5}, direction = 4, type = "output"}
      ent{name = "infinity-chest", position = {x - 4.5, y + 0.5}}.set_infinity_container_filter(1, {name = item, count = 200, mode = "at-least"})
    end
  else
    for k = 1, 2 do ent{name = "fast-transport-belt", position = {x - k + 0.5, y + 0.5}, direction = 12} end
    ent{name = "fast-loader", position = {x - 3, y + 0.5}, direction = 12, type = "input"}
    ent{name = "steel-chest", position = {x - 4.5, y + 0.5}} ent{name = "lightning-rod", position = {x - 4.5, y + 2.5}}
  end
end
rcon.print("fed " .. #ARGS.words)

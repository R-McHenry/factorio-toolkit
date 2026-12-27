-- the bench only. ARGS: shut|open X,Y (a drain's port cell): the chest there takes one stack and no more / all again.
--   cut|give X,Y (a feed's port cell, coming from north): its source stops / starts.  stamp X0,Y0,X1,Y1: what stands there.
local s, F = game.planets.fulgora.surface, game.forces.player
local a, x, y = ARGS.words[1], nil, nil
if a == "stamp" then
  local x0, y0, x1, y1 = ARGS.words[2]:match("(-?%d+),(-?%d+),(-?%d+),(-?%d+)")
  local o = {}
  for _, e in pairs(s.find_entities_filtered{force = F, area = {{tonumber(x0), tonumber(y0)}, {tonumber(x1), tonumber(y1)}}}) do
    o[#o + 1] = e.name .. "@" .. e.position.x .. "," .. e.position.y .. ":" .. e.direction end
  rcon.print(table.concat(o, "\n")) return
end
x, y = ARGS.words[2]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
if a == "shut" or a == "open" then
  local c = s.find_entities_filtered{name = "steel-chest", position = {x - 4.5, y + 0.5}}[1]
  local inv = c.get_inventory(defines.inventory.chest)
  if a == "shut" then inv.set_bar(1) else inv.clear() inv.set_bar() end
elseif a == "cutE" or a == "giveE" then
  local c = s.find_entities_filtered{name = "infinity-chest", position = {x + 5.5, y + 0.5}}[1]
  if a == "cutE" then c.set_infinity_container_filter(1, nil) c.get_inventory(defines.inventory.chest).clear()
  else c.set_infinity_container_filter(1, {name = ARGS.words[3], count = 200, mode = "at-least"}) end
else
  local c = s.find_entities_filtered{name = "infinity-chest", position = {x + 0.5, y - 4.5}}[1]
  if a == "cut" then c.set_infinity_container_filter(1, nil) for _, e in pairs({c}) do e.get_inventory(defines.inventory.chest).clear() end
  else c.set_infinity_container_filter(1, {name = "scrap", count = 200, mode = "at-least"}) end
end
rcon.print(a .. " ok")

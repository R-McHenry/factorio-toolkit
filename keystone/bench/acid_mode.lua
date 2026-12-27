-- the bench only. ARGS: what ... : cut|give belt:ITEM@X,Y ; acid cut|give ; batt cut|give ; full|take robots-kind X,Y W H ; shut|open drain:FLUID@X,Y ; stop|go X,Y (a belt output's loader)
local s, F = game.surfaces.nauvis, game.forces.player
local w = ARGS.words
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name) return e end
if w[1] == "flush" then
  -- flush WHAT: take away what the block still holds of a cut input, and say how much that was
  local what, n = w[2], 0
  for _, e in pairs(s.find_entities_filtered{area = {{29, 170}, {100, 240}}, type = {"transport-belt", "underground-belt", "splitter"}}) do
    for i = 1, e.get_max_transport_line_index() do
      local l = e.get_transport_line(i) local c = l.get_item_count(what)
      if c > 0 then n = n + l.remove_item{name = what, count = c} end end end
  rcon.print("held " .. math.floor(n) .. " " .. what)
  return
end
if w[1] == "cut" or w[1] == "give" then
  local item, x, y = w[2]:match("^([%w-]+)@(-?%d+),(-?%d+)$")
  local c = s.find_entities_filtered{position = {tonumber(x) - 5.5, tonumber(y) + 0.5}, type = "infinity-container"}[1]
  if w[1] == "cut" then c.set_infinity_container_filter(1, nil) c.get_inventory(defines.inventory.chest).clear()
  else c.set_infinity_container_filter(1, {name = item, count = 100, mode = "at-least"}) end
elseif w[1] == "acid" or w[1] == "batt" then
  local p = w[1] == "acid" and {38.5, 167.5} or {30.5, 200.5}
  if w[2] == "cut" then s.find_entities_filtered{position = p, name = w[1] == "acid" and "pipe" or "fast-transport-belt"}[1].destroy()
  else ent{name = w[1] == "acid" and "pipe" or "fast-transport-belt", position = p, direction = w[1] == "batt" and 8 or nil} end
elseif w[1] == "shut" then local x, y = w[2]:match("(-?%d+),(-?%d+)")
  s.find_entities_filtered{position = {tonumber(x) - 0.5, tonumber(y) + 0.5}, name = "infinity-pipe"}[1].destroy()
elseif w[1] == "open" then local f, x, y = w[2]:match("^([%w-]+)@(-?%d+),(-?%d+)$")
  ent{name = "infinity-pipe", position = {tonumber(x) - 0.5, tonumber(y) + 0.5}}.set_infinity_pipe_filter{name = f, percentage = 0, mode = "at-most"}
elseif w[1] == "stop" or w[1] == "go" then local x, y = w[2]:match("(-?%d+),(-?%d+)")
  local c = s.find_entities_filtered{position = {tonumber(x) - 5.5, tonumber(y) + 0.5}, type = {"infinity-container", "container"}}[1]
  c.destroy()
  local p = {tonumber(x) - 5.5, tonumber(y) + 0.5}
  if w[1] == "stop" then ent{name = "wooden-chest", position = p}.get_inventory(defines.inventory.chest).set_bar(1)
  else ent{name = "infinity-chest", position = p}.remove_unfiltered_items = true end
else
  -- full|take KIND X,Y: fill the kind's chest to its limit, or empty it
  local kind, x, y = w[2], w[3]:match("(-?%d+),(-?%d+)")
  x, y = tonumber(x), tonumber(y)
  local c = s.find_entities_filtered{position = kind == "construction-robot" and {x + 12.5, y + 9.5} or {x + 5.5, y + 10.5}, type = "logistic-container"}[1]
  if w[1] == "full" then c.insert{name = kind, count = (kind == "construction-robot" and 200 or 100) - c.get_item_count(kind)}
  else c.get_inventory(defines.inventory.chest).clear() end
end
rcon.print("ok " .. w[1])

-- the bench only. ARGS: cut|give belt|pipe ITEM@X,Y ; flush ITEM X0,Y0,X1,Y1 ; full|drain out@X,Y ; shut|open FLUID@X,Y ; stamp X0,Y0,X1,Y1
local s, F = game.planets.vulcanus.surface, game.forces.player
local w = ARGS.words
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name) return e end
local function xy(a) local x, y = a:match("(-?%d+),(-?%d+)") return tonumber(x), tonumber(y) end
local function area(a) local x0, y0, x1, y1 = a:match("(-?%d+),(-?%d+),(-?%d+),(-?%d+)") return {{tonumber(x0), tonumber(y0)}, {tonumber(x1), tonumber(y1)}} end
if w[1] == "stamp" then
  local r = {}
  for _, e in pairs(s.find_entities_filtered{area = area(w[2]), force = F}) do r[#r + 1] = e.unit_number .. " " .. e.name .. " " .. e.position.x .. "," .. e.position.y .. " " .. e.direction end
  table.sort(r) rcon.print(table.concat(r, "\n")) return
end
if w[1] == "flush" then
  local n = 0
  for _, e in pairs(s.find_entities_filtered{area = area(w[3]), type = {"transport-belt", "underground-belt", "splitter"}}) do
    for i = 1, e.get_max_transport_line_index() do local l = e.get_transport_line(i) local c = l.get_item_count(w[2])
      if c > 0 then n = n + l.remove_item{name = w[2], count = c} end end end
  rcon.print("flushed " .. n .. " " .. w[2]) return
end
local item = (w[3] or w[2] or ""):match("^([%a-]+)@")
local x, y = xy(w[3] or w[2])
if w[2] == "belt" then
  local c = s.find_entities_filtered{position = {x - 4.5, y + 0.5}, name = "infinity-chest"}[1]
  if w[1] == "cut" then c.set_infinity_container_filter(1, nil) c.get_inventory(defines.inventory.chest).clear()
  else c.set_infinity_container_filter(1, {name = item, count = 100, mode = "at-least"}) end
elseif w[2] == "pipe" then
  if w[1] == "cut" then s.find_entities_filtered{position = {x - 0.5, y + 0.5}, name = "infinity-pipe"}[1].destroy()
  else ent{name = "infinity-pipe", position = {x - 0.5, y + 0.5}}.set_infinity_pipe_filter{name = item, percentage = 1, mode = "at-least", temperature = item == "steam" and 500 or nil} end
elseif w[1] == "shut" then s.find_entities_filtered{position = {x - 0.5, y + 0.5}, name = "infinity-pipe"}[1].destroy()
elseif w[1] == "open" then ent{name = "infinity-pipe", position = {x - 0.5, y + 0.5}}.set_infinity_pipe_filter{name = item, percentage = 0, mode = "at-most"}
else
  -- full: the drain chest gives way to a chest that takes nothing; drain: an emptying chest again
  for _, c in pairs(s.find_entities_filtered{position = {x - 4.5, y + 0.5}, type = {"container", "infinity-container"}}) do c.destroy() end
  local p = {x - 4.5, y + 0.5}
  if w[1] == "full" then ent{name = "wooden-chest", position = p}.get_inventory(defines.inventory.chest).set_bar(1)
  else ent{name = "infinity-chest", position = p}.remove_unfiltered_items = true end
end
rcon.print("ok")

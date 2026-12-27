-- the bench only. ARGS: cut|give belt:ITEM@X,Y | pipe:FLUID@X,Y ; shut|open drain:FLUID@X,Y ; full|drain out@X,Y ; stamp X0,Y0,X1,Y1 ;
-- take X0,Y0,X1,Y1 (empties the provider chests, prints what was in them) ; status X0,Y0,X1,Y1
local s, F = game.planets.vulcanus.surface, game.forces.player
local w = ARGS.words
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name) return e end
local function area(a) local x0, y0, x1, y1 = a:match("(-?%d+),(-?%d+),(-?%d+),(-?%d+)") return {{tonumber(x0), tonumber(y0)}, {tonumber(x1), tonumber(y1)}} end
if w[1] == "stamp" then
  local r = {}
  for _, e in pairs(s.find_entities_filtered{area = area(w[2]), force = F}) do r[#r + 1] = e.unit_number .. " " .. e.name .. " " .. e.position.x .. "," .. e.position.y .. " " .. e.direction end
  rcon.print(table.concat(r, "\n")) return
end
if w[1] == "take" then
  local o = {}
  for _, e in pairs(s.find_entities_filtered{area = area(w[2]), name = "passive-provider-chest"}) do
    local inv = e.get_inventory(defines.inventory.chest)
    for _, c in pairs(inv.get_contents()) do o[#o + 1] = c.name .. "=" .. c.count end
    inv.clear()
  end
  rcon.print("chests: " .. table.concat(o, " ")) return
end
for i = 2, #w do
  local kind, item, x, y = w[i]:match("^(%a+):([^@]*)@(-?%d+),(-?%d+)$")
  x, y = tonumber(x), tonumber(y)
  if kind == "belt" then
    local c = s.find_entities_filtered{position = {x - 4.5, y + 0.5}, name = "infinity-chest"}[1]
    if w[1] == "cut" then c.set_infinity_container_filter(1, nil) c.get_inventory(defines.inventory.chest).clear()
    else c.set_infinity_container_filter(1, {name = item, count = 100, mode = "at-least"}) end
  elseif kind == "pipe" then
    if w[1] == "cut" then s.find_entities_filtered{position = {x - 0.5, y + 0.5}, name = "infinity-pipe"}[1].destroy()
    else ent{name = "infinity-pipe", position = {x - 0.5, y + 0.5}}.set_infinity_pipe_filter{name = item, percentage = 1, mode = "at-least"} end
  elseif kind == "drain" then
    if w[1] == "shut" then s.find_entities_filtered{position = {x - 0.5, y + 0.5}, name = "infinity-pipe"}[1].destroy()
    else ent{name = "infinity-pipe", position = {x - 0.5, y + 0.5}}.set_infinity_pipe_filter{name = item, percentage = 0, mode = "at-most"} end
  else
    for _, c in pairs(s.find_entities_filtered{position = {x - 4.5, y + 0.5}, type = {"container", "infinity-container"}}) do c.destroy() end
    local p = {x - 4.5, y + 0.5}
    if w[1] == "full" then ent{name = "wooden-chest", position = p}.get_inventory(defines.inventory.chest).set_bar(1)
    else ent{name = "infinity-chest", position = p}.remove_unfiltered_items = true end
  end
end
rcon.print("ok")

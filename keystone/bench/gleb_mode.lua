-- the bench only. ARGS: WHAT X,Y [N]: cut|give (the two fruit feeds), shut|open (the packs and seeds drains),
-- off|on (the main grid's power), stamp (every piece of the force in the copy: name@x,y:direction)
local s, F = game.planets.gleba.surface, game.forces.player
local what = ARGS.words[1]
local X, Y = ARGS.words[2]:match("(-?%d+),(-?%d+)") X, Y = tonumber(X), tonumber(Y)
if what == "cut" or what == "give" then
  for y, item in pairs({[0] = "yumako", [2] = "jellynut"}) do
    local c = s.find_entities_filtered{name = "infinity-chest", position = {X - 4.5, Y + y + 0.5}}[1]
    if what == "cut" then c.set_infinity_container_filter(1, nil) c.get_inventory(defines.inventory.chest).clear()
    else c.set_infinity_container_filter(1, {name = item, count = 100, mode = "exactly"}) end
  end
elseif what == "shut" or what == "open" then
  for _, y in pairs({9, 18}) do
    local inv = s.find_entities_filtered{name = "steel-chest", position = {X - 4.5, Y + y + 0.5}}[1].get_inventory(defines.inventory.chest)
    if what == "shut" then inv.set_bar(2) else inv.set_bar() inv.clear() end
  end
elseif what == "off" then
  s.find_entities_filtered{name = "electric-energy-interface", position = {X + 33, Y - 3}}[1].destroy()
elseif what == "on" then
  assert(s.create_entity{name = "electric-energy-interface", position = {X + 33, Y - 3}, force = F})
elseif what == "stamp" then
  local n = tonumber(ARGS.words[3] or "1")
  local o = {}
  for _, e in pairs(s.find_entities_filtered{force = F, area = {{X, Y}, {X + 38 * n, Y + 46}}}) do o[#o + 1] = e.name .. "@" .. e.position.x .. "," .. e.position.y .. ":" .. e.direction end
  rcon.print(table.concat(o, "\n")) return
end
rcon.print(what .. " " .. X .. "," .. Y .. " tick " .. game.tick)

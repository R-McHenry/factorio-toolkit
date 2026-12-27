-- test means only: no enemies, coal at the west port, drains on the three outputs, free power. ARGS: none. Run it again after the paste: it joins the free power to the district.
local s, F = game.surfaces.nauvis, game.forces.player
local nests = 0
for _, e in pairs(s.find_entities_filtered{force = "enemy"}) do e.destroy() nests = nests + 1 end
game.map_settings.enemy_expansion.enabled = false
game.map_settings.pollution.enabled = false
s.clear_pollution()
F.technologies["steel-processing"].researched = true
local x = 446
local out = {"enemies removed " .. nests}
for _, p in pairs({{"in", -84}, {"out", -88}, {"out", -73}, {"out", -53}}) do
  local input, y = p[1] == "in", p[2]
  local b, l = "fast-transport-belt", "fast-loader"
  if not input then b, l = "express-transport-belt", "express-loader" end
  for k = 1, 3 do assert(s.create_entity{name = b, position = {x - k + 0.5, y + 0.5}, direction = input and 4 or 12, force = F}) end
  local e = s.create_entity{name = l, position = {x - 4, y + 0.5}, direction = input and 4 or 12, force = F, type = input and "output" or "input"}
  local c = s.create_entity{name = "infinity-chest", position = {x - 5.5, y + 0.5}, force = F}
  if input then c.set_infinity_container_filter(1, {name = "coal", count = 100, mode = "at-least"}) else c.remove_unfiltered_items = true end
  out[#out + 1] = p[1] .. " y=" .. y .. " " .. tostring(e ~= nil and e.valid and c.valid)
end
assert(s.create_entity{name = "electric-energy-interface", position = {438, -79}, force = F})
for _, px in pairs({440, 446, 452}) do
  local at = s.find_non_colliding_position("medium-electric-pole", {px + 0.5, -79.5}, 4, 0.5, true)
  assert(s.create_entity{name = "medium-electric-pole", position = at, force = F})
end
rcon.print(table.concat(out, "; "))

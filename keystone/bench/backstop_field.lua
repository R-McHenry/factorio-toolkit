-- the bench only, the eastern iron districts with the steel row's backstop, on their ground. ARGS:
--   ground X0 Y0 X1 Y1   make the chunks and clear trees and rocks in the box
--   feed2                the second district's ports: coal from the north, drains on steel and plates, free power
--   gone NAME:X:Y ...    take away the standing pieces a changeover replaces
--   shut X Y             take away the drain loader at X,Y
--   count                one line a row: tick, furnaces' finished products, iron ore in the row (belts and furnaces)
local s, F = game.surfaces.nauvis, game.forces.player
local w = ARGS.words
if w[1] == "ground" then
  local x0, y0, x1, y1 = tonumber(w[2]), tonumber(w[3]), tonumber(w[4]), tonumber(w[5])
  s.request_to_generate_chunks({(x0 + x1) / 2, (y0 + y1) / 2}, 5) s.force_generate_chunk_requests()
  local n = 0 for _, e in pairs(s.find_entities_filtered{area = {{x0, y0}, {x1, y1}}, type = {"tree", "simple-entity"}}) do e.destroy() n = n + 1 end
  for _, e in pairs(s.find_entities_filtered{force = "enemy"}) do e.destroy() n = n + 1 end
  game.map_settings.enemy_expansion.enabled = false s.peaceful_mode = true
  rcon.print("cleared " .. n)
elseif w[1] == "feed2" then
  F.technologies["steel-processing"].researched = true
  local function mk(n, x, y, d, extra)
    local t = {name = n, position = {x, y}, direction = d or 0, force = F}
    for k, v in pairs(extra or {}) do t[k] = v end
    return assert(s.create_entity(t), n .. " " .. x .. "," .. y)
  end
  for _, p in ipairs({{"coal", 510}, {false, 512}, {false, 514}}) do
    local x, item = p[2] + 0.5, p[1]
    local d = item and defines.direction.south or defines.direction.north
    for k = 1, 3 do mk(item and "fast-transport-belt" or "express-transport-belt", x, -236 - k + 0.5, d) end
    mk(item and "fast-loader" or "express-loader", x, -240, d, {type = item and "output" or "input"})
    local c = mk("infinity-chest", x, -241.5)
    if item then c.set_infinity_container_filter(1, {name = item, count = 100, mode = "at-least"}) else c.remove_unfiltered_items = true end
  end
  mk("electric-energy-interface", 505, -231)
  mk("substation", 508, -229)
  rcon.print("fed")
elseif w[1] == "gone" then
  local n = 0
  for i = 2, #w do
    local name, x, y = w[i]:match("^([^:]+):(-?%d+):(-?%d+)$")
    for _, e in pairs(s.find_entities_filtered{name = name, area = {{x + 0.1, y + 0.1}, {x + 0.9, y + 0.9}}}) do e.destroy() n = n + 1 end
  end
  rcon.print("took " .. n)
elseif w[1] == "shut" then
  local e = s.find_entities_filtered{area = {{tonumber(w[2]) + 0.1, tonumber(w[3]) + 0.1}, {tonumber(w[2]) + 0.9, tonumber(w[3]) + 0.9}}, type = {"loader", "loader-1x1"}}[1]
  rcon.print("shut " .. tostring(e ~= nil)) if e then e.destroy() end
else
  local rows = {{"E.pa", 456, -94, 512, -81}, {"E.pb", 456, -79, 512, -66}, {"E.st", 456, -64, 512, -43},
    {"E2.st", 520, -231, 576, -210}, {"E2.pa", 520, -209, 576, -196}}
  for _, r in ipairs(rows) do
    local area = {{r[2], r[3]}, {r[4], r[5]}}
    local plates, steel, ore, got = 0, 0, 0, 0
    for _, e in pairs(s.find_entities_filtered{area = area, type = "furnace"}) do
      local rec = e.get_recipe() or (e.previous_recipe and e.previous_recipe.name)
      if rec and type(rec) ~= "string" then rec = type(rec.name) == "string" and rec.name or rec.name.name end
      if rec == "steel-plate" then steel = steel + e.products_finished else plates = plates + e.products_finished end
      ore = ore + (e.get_inventory(defines.inventory.crafter_input).get_item_count("iron-ore"))
      if rec == "iron-plate" and e.is_crafting() then ore = ore + 1 end
    end
    for _, e in pairs(s.find_entities_filtered{area = area, type = {"transport-belt", "underground-belt", "splitter"}}) do
      for i = 1, e.get_max_transport_line_index() do ore = ore + e.get_transport_line(i).get_item_count("iron-ore") end
    end
    rcon.print(string.format("%s t=%d plates=%d steel=%d ore=%d", r[1], game.tick, plates, steel, ore))
  end
end

-- the bench only (nuclear): ARGS: X,Y (the block's origin) then any of
--   feed      water on the west water port, an endless chest of fuel on the fuel port, a chest that takes the used cells
--   load MW   the only load on the block's grid (an energy interface under the pole at 11,10), set to MW
--   cut | give   the fuel chest emptied and unfiltered (the belt is cleared too) | filled again
--   dark      the load taken off the grid's sight: nothing to do (see nuclear_mode.lua)
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name .. " " .. t.position[1] .. "," .. t.position[2]) return e end
local function chest(cy) return s.find_entities_filtered{position = {x - 5.5, y + cy + 0.5}, type = "infinity-container"}[1] end
local what = ARGS.words[2]
if what == "feed" then
  ent{name = "infinity-pipe", position = {x - 0.5, y + 92.5}}.set_infinity_pipe_filter{name = "water", percentage = 1, mode = "at-least"}
  for _, row in pairs({{2, true}, {0, false}}) do
    local cy, input = row[1], row[2]
    local d = input and 4 or 12
    for k = 1, 3 do ent{name = "fast-transport-belt", position = {x - k + 0.5, y + cy + 0.5}, direction = d} end
    ent{name = "fast-loader", position = {x - 4, y + cy + 0.5}, direction = d, type = input and "output" or "input"}
    local c = ent{name = "infinity-chest", position = {x - 5.5, y + cy + 0.5}}
    if input then c.set_infinity_container_filter(1, {name = "uranium-fuel-cell", count = 50, mode = "at-least"}) else c.remove_unfiltered_items = true end
  end
  rcon.print("fed")
elseif what == "load" then
  local e = s.find_entities_filtered{area = {{x + 11, y + 6}, {x + 16, y + 10}}, name = "electric-energy-interface"}[1]
  if not e then e = ent{name = "electric-energy-interface", position = {x + 13, y + 8}} end
  local per = tonumber(ARGS.words[3]) * 1e6 / 60
  e.power_production = 0 e.electric_buffer_size = math.max(per * 2, 1) e.power_usage = per e.energy = 0
  rcon.print("load " .. ARGS.words[3] .. " MW")
elseif what == "cut" then
  local c = chest(2) c.set_infinity_container_filter(1, nil) c.get_inventory(defines.inventory.chest).clear()
  local n = 0
  for _, b in pairs(s.find_entities_filtered{area = {{x - 6, y}, {x + 48, y + 93}}, type = {"transport-belt", "underground-belt", "splitter", "loader"}}) do
    for i = 1, b.get_max_transport_line_index() do
      local l = b.get_transport_line(i) local k = l.get_item_count("uranium-fuel-cell")
      if k > 0 then n = n + l.remove_item{name = "uranium-fuel-cell", count = k} end
    end
  end
  rcon.print("cut, " .. n .. " cells taken off the belts")
elseif what == "give" then
  chest(2).set_infinity_container_filter(1, {name = "uranium-fuel-cell", count = 50, mode = "at-least"})
  rcon.print("given")
end

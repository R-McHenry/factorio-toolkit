-- the bench only: starve or feed a block. ARGS: X,Y orehalf|orefull DY | coalcut|coalon DY | outstop|outgo DY
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local mode, py = ARGS.words[2], y + tonumber(ARGS.words[3])
local function at(dx, name) return s.find_entities_filtered{position = {x + dx, py + 0.5}, type = name}[1] end
if mode == "orehalf" or mode == "orefull" then
  local half = mode == "orehalf"
  local c = at(-5.5, "infinity-container")
  local item = c.get_infinity_container_filter(1).name
  for k = 1, 3 do local b = at(-k + 0.5, "transport-belt") b.destroy() end
  s.find_entities_filtered{position = {x - 4, py + 0.5}, type = {"loader", "loader-1x1"}}[1].destroy()
  for k = 1, 3 do assert(s.create_entity{name = half and "transport-belt" or "fast-transport-belt", position = {x - k + 0.5, py + 0.5}, direction = 4, force = F}) end
  assert(s.create_entity{name = half and "loader" or "fast-loader", position = {x - 4, py + 0.5}, direction = 4, force = F, type = "output"})
elseif mode == "outstop" then
  local l = s.find_entities_filtered{position = {x - 4, py + 0.5}, name = "express-loader"}[1] l.destroy()
elseif mode == "outgo" then
  assert(s.create_entity{name = "express-loader", position = {x - 4, py + 0.5}, direction = 12, force = F, type = "input"})
else
  local c = at(-5.5, "infinity-container")
  if mode == "coalcut" then c.set_infinity_container_filter(1, nil) c.get_inventory(defines.inventory.chest).clear()
  else c.set_infinity_container_filter(1, {name = "coal", count = 100, mode = "at-least"}) end
end
rcon.print(mode .. " done")

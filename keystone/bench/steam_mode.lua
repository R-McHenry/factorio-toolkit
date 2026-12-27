-- the bench only. ARGS: X,Y load MW | coalcut | coalon
local s = game.surfaces.nauvis
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
if ARGS.words[2] == "load" then
  local e = s.find_entities_filtered{area = {{x - 2, y + 1}, {x, y + 3}}, name = "electric-energy-interface"}[1]
  local per = tonumber(ARGS.words[3]) * 1e6 / 60
  e.electric_buffer_size = per * 2 e.power_usage = per
else
  local c = s.find_entities_filtered{position = {x - 5.5, y + 13.5}, type = "infinity-container"}[1]
  if ARGS.words[2] == "coalcut" then c.set_infinity_container_filter(1, nil) c.get_inventory(defines.inventory.chest).clear()
  else c.set_infinity_container_filter(1, {name = "coal", count = 100, mode = "at-least"}) end
end
rcon.print(table.concat(ARGS.words, " "))

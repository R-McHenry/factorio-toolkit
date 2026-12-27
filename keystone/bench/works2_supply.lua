-- the bench only: cut or give back a supply, or ration steel. ARGS: X,Y steel|lubricant cut|give  -- or  X,Y steel ration N
local s = game.surfaces.nauvis
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local what, how = ARGS.words[2], ARGS.words[3]
if what == "lubricant" then
  local p = s.find_entities_filtered{position = {x - 0.5, y + 36.5}, name = "infinity-pipe"}[1]
  p.set_infinity_pipe_filter{name = "lubricant", percentage = how == "cut" and 0 or 1, mode = "exactly"}
  if how == "cut" then p.clear_fluid_inside() end
else
  local c = s.find_entities_filtered{position = {x - 5.5, y + 30.5}, name = "infinity-chest"}[1]
  if how == "cut" then c.set_infinity_container_filter(1, nil) c.get_inventory(defines.inventory.chest).clear()
  elseif how == "give" then c.set_infinity_container_filter(1, {name = "steel-plate", count = 100, mode = "at-least"})
  else  -- ration: a plain chest, topped by N a minute
    if c then c.destroy() c = s.create_entity{name = "steel-chest", position = {x - 5.5, y + 30.5}, force = game.forces.player} end
    c = c or s.find_entities_filtered{position = {x - 5.5, y + 30.5}, name = "steel-chest"}[1]
    local n = tonumber(ARGS.words[4])
    c.insert{name = "steel-plate", count = n}
  end
end
rcon.print(what .. " " .. how)

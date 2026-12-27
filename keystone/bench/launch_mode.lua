-- the bench only: cut or give a feed, or hold a fluid feed at a level. ARGS: cut|give ITEM@X,Y  |  level FLUID@X,Y PERCENT
-- (X,Y is the port cell; a belt's chest is 5.5 west of it, a pipe's infinity pipe 0.5 west)
local s = game.surfaces.nauvis
local what = ARGS.words[1]
local item, xs, ys = ARGS.words[2]:match("^([%w-]+)@(-?%d+),(-?%d+)$")
local x, y = tonumber(xs), tonumber(ys)
local c = s.find_entities_filtered{position = {x - 5.5, y + 0.5}, name = "infinity-chest"}[1]
local p = s.find_entities_filtered{position = {x - 0.5, y + 0.5}, name = "infinity-pipe"}[1]
if c then
  if what == "cut" then c.set_infinity_container_filter(1, nil) c.get_inventory(defines.inventory.chest).clear()
  else c.set_infinity_container_filter(1, {name = item, count = 100, mode = "at-least"}) end
else
  if what == "cut" then p.set_infinity_pipe_filter(nil) p.clear_fluid_inside()
  elseif what == "give" then p.set_infinity_pipe_filter{name = item, percentage = 1, mode = "at-least"}
  else p.set_infinity_pipe_filter{name = item, percentage = tonumber(ARGS.words[3]) / 100, mode = "exactly"} end
end
rcon.print(what .. " " .. ARGS.words[2])

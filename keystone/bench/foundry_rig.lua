-- the bench only; everything here is given free. (X,Y is a port cell on a block's west edge: the rig stands west of it.)
-- ARGS: in:ITEM@X,Y (a full fast belt) out@X,Y (express loader into a chest that destroys) power@X,Y (an endless source and two poles by X,Y)
--   cut:ITEM@X,Y give:ITEM@X,Y (the source of that belt)  shut@X,Y open@X,Y (the taker stops)  dark@X,Y light@X,Y (the source)
local s, F = game.surfaces.nauvis, game.forces.player
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name .. " " .. t.position[1] .. "," .. t.position[2]) return e end
local function at(x, y, what) return s.find_entities_filtered{position = {x, y}, name = what}[1] end
for _, word in ipairs(ARGS.words) do
  local kind, item, x, y = word:match("^(%a+):?([%w-]*)@(-?%d+),(-?%d+)$") x, y = tonumber(x), tonumber(y)
  if kind == "in" or kind == "out" then
    local input = kind == "in"
    for k = 1, 2 do ent{name = input and "fast-transport-belt" or "express-transport-belt", position = {x - k + 0.5, y + 0.5}, direction = input and 4 or 12} end
    ent{name = input and "fast-loader" or "express-loader", position = {x - 3, y + 0.5}, direction = input and 4 or 12, type = input and "output" or "input"}
    local c = ent{name = "infinity-chest", position = {x - 4.5, y + 0.5}}
    if input then c.set_infinity_container_filter(1, {name = item, count = 100, mode = "at-least"}) else c.remove_unfiltered_items = true end
  elseif kind == "power" or kind == "light" then
    ent{name = "electric-energy-interface", position = {x, y}}
    if kind == "power" then
      -- the source's poles; wired to one pole of the block
      local p = ent{name = "medium-electric-pole", position = {x + 2.5, y + 0.5}}
      local q = s.find_entities_filtered{area = {{x + 3, y - 3}, {x + 14, y + 6}}, name = "medium-electric-pole"}
      assert(#q > 0, "no pole near the source")
      p.get_wire_connector(defines.wire_connector_id.pole_copper, true).connect_to(q[1].get_wire_connector(defines.wire_connector_id.pole_copper, true), false, defines.wire_origin.script)
    end
  elseif kind == "dark" then at(x, y, "electric-energy-interface").destroy()
  elseif kind == "cut" then local c = at(x - 4.5, y + 0.5, "infinity-chest") c.set_infinity_container_filter(1, nil) c.get_inventory(defines.inventory.chest).clear()
  elseif kind == "give" then at(x - 4.5, y + 0.5, "infinity-chest").set_infinity_container_filter(1, {name = item, count = 100, mode = "at-least"})
  elseif kind == "shut" or kind == "open" then
    local l = s.find_entities_filtered{area = {{x - 4, y}, {x - 2, y + 1}}, name = "express-loader"}[1] l.disabled_by_script = kind == "shut"
  end
end
rcon.print("ok tick " .. game.tick)

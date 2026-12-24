-- ARGS SURFACE...: hands that hold what the machine before them will not take: one rotted nutrient held for sixty hours kept the second egg chamber of Gleba empty
for _, name in ipairs(ARGS.words) do
  for _, e in pairs(game.surfaces[name].find_entities_filtered{type = "inserter"}) do
    local h, t = e.held_stack, e.drop_target
    if h.valid_for_read and t and t.valid and (t.type == "assembling-machine" or t.type == "furnace" or t.type == "lab" or t.type == "ammo-turret" or t.type == "boiler" or t.type == "reactor")
      and e.status == defines.entity_status.waiting_for_space_in_destination and not t.can_insert{name = h.name, count = 1} then
      local r = t.type == "assembling-machine" and t.get_recipe()
      local eats = false
      if r then for _, i in pairs(r.ingredients) do if i.name == h.name then eats = true end end end
      if not eats then rcon.print(name .. " " .. e.name .. " " .. math.floor(e.position.x) .. "," .. math.floor(e.position.y) .. " holds " .. h.name .. " before " .. t.name .. (r and " " .. r.name or "")) end
    end
  end
end

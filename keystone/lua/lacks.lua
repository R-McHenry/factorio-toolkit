-- what a platform still lacks of what it asks for, and its free slots: hub=NAME. A look, nothing changed.
for _, p in pairs(game.forces.player.platforms) do if p.name == ARGS.kv.hub and p.hub then local r, v = {}, p.hub.get_inventory(defines.inventory.hub_main)
  for _, s in pairs(p.hub.get_logistic_sections().sections) do for i = 1, s.filters_count do local f = s.get_slot(i) if f.value and (f.min or 0) > p.hub.get_item_count(f.value.name) then
    r[#r + 1] = f.value.name .. " " .. p.hub.get_item_count(f.value.name) .. "/" .. f.min .. " (" .. (f.import_from and tostring(f.import_from.name) or "any") .. ")" end end end
  rcon.print(p.name .. " free " .. v.count_empty_stacks() .. "/" .. #v .. ", ghosts " .. #p.surface.find_entities_filtered{name = "entity-ghost"} .. "; lacks " .. (#r == 0 and "nothing" or table.concat(r, ", "))) end end

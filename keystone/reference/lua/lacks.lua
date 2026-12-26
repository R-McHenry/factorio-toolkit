-- what a platform still lacks of what it asks for, over all its lists together (the game adds them up), and its free slots: hub=NAME. A look, nothing changed.
for _, p in pairs(game.forces.player.platforms) do if p.name == ARGS.kv.hub and p.hub then local r, v, sum, from = {}, p.hub.get_inventory(defines.inventory.hub_main), {}, {}
  for _, s in pairs(p.hub.get_logistic_sections().sections) do for i = 1, s.filters_count do local f = s.get_slot(i) if f.value then local n = f.value.name sum[n] = (sum[n] or 0) + (f.min or 0) from[n] = f.import_from and tostring(f.import_from.name) or "any" end end end
  for n, c in pairs(sum) do local have = p.hub.get_item_count(n) if have < c then r[#r + 1] = n .. " " .. have .. "/" .. c .. " (" .. from[n] .. ")" end end
  rcon.print(p.name .. " free " .. v.count_empty_stacks() .. "/" .. #v .. ", ghosts " .. #p.surface.find_entities_filtered{name = "entity-ghost"} .. "; lacks " .. (#r == 0 and "nothing" or table.concat(r, ", "))) end end

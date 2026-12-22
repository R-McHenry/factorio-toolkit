-- what a ship over its planet still waits for, and the silos: lab/hold.lua NAME
local f = game.forces.player
for _, p in pairs(f.platforms) do if p.name == (ARGS.words[1] or "swallow") then
  local h, o = p.hub, {}
  for _, sec in pairs(h.get_logistic_sections().sections) do if sec.active then for _, q in pairs(sec.filters) do if q.value and (q.min or 0) > h.get_item_count(q.value.name) then
    o[#o + 1] = q.value.name .. " " .. h.get_item_count(q.value.name) .. "/" .. q.min .. "<" .. tostring(q.import_from and (q.import_from.name or q.import_from) or "-") end end end end
  local inv = h.get_inventory(defines.inventory.hub_main)
  rcon.print(p.name .. " at " .. tostring(p.space_location and p.space_location.name) .. ", free slots " .. inv.count_empty_stacks() .. " of " .. #inv .. ", lacks " .. table.concat(o, ", "))
end end
for _, s in pairs(game.surfaces) do for _, e in pairs(s.find_entities_filtered{type = "rocket-silo"}) do
  local st for k, v in pairs(defines.entity_status) do if v == e.status then st = k end end
  local rs for k, v in pairs(defines.rocket_silo_status) do if v == e.rocket_silo_status then rs = k end end
  rcon.print(s.name .. " silo " .. e.position.x .. "," .. e.position.y .. " " .. tostring(st) .. " " .. tostring(rs) .. " parts " .. e.rocket_parts .. " launched " .. f.rockets_launched)
end end
rcon.print(string.format("%.2f h", game.tick / 216000))

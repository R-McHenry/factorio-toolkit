-- A request set by hand in a platform's hub, as its own screen has it: hub=PLATFORM [least=N] ITEM=N ... from Nauvis, a load of N of each at the least; hub=PLATFORM alone takes the list away.
-- For the last few pieces of a hull: the silo sends what ghosts ask for only in whole rockets or when all that a platform lacks is in stock, and ten panels lay beside it for an hour.
local kv = ARGS.kv for _, p in pairs(game.forces.player.platforms) do if p.name == kv.hub and p.hub then
  local L, sec = p.hub.get_logistic_sections() for _, s in pairs(L.sections) do if s.group == "asked-" .. kv.hub then sec = s end end sec = sec or L.add_section("asked-" .. kv.hub)
  for i = sec.filters_count, 1, -1 do sec.clear_slot(i) end local i, o = 0, {}
  for k, v in pairs(kv) do if prototypes.item[k] then i = i + 1 sec.set_slot(i, {value = {type = "item", name = k, quality = "normal", comparator = "="}, min = tonumber(v), import_from = "nauvis", minimum_delivery_count = tonumber(kv.least or 1)}) o[#o + 1] = k .. " " .. v end end
  rcon.print(kv.hub .. " asks by hand for " .. (i == 0 and "nothing" or table.concat(o, ", "))) end end

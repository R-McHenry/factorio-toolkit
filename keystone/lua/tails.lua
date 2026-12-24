-- The hub's request screen gone through by hand: where a platform over a planet lacks less of an item than the least load its list allows, the least load becomes what is lacking. Two panels of fourteen lay beside the silo, and seven was the least it would send.
local n = {} for _, p in pairs(game.forces.player.platforms) do if p.hub and p.space_location then for _, s in pairs(p.hub.get_logistic_sections().sections) do if s.is_manual then for i = 1, s.filters_count do local f = s.get_slot(i)
  if f.value and f.min and f.import_from and f.import_from.name == p.space_location.name then local miss = f.min - p.hub.get_item_count(f.value.name)
    if miss > 0 and miss < (f.minimum_delivery_count or 1) then f.minimum_delivery_count = miss s.set_slot(i, f) n[#n + 1] = p.name .. ": " .. f.value.name .. " " .. miss end end end end end end end
rcon.print(#n == 0 and "no tails" or "least load lowered to what lacks, " .. table.concat(n, ", "))

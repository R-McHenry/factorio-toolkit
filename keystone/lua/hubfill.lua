-- the bench only: what the hub of PLATFORM asks for by its lists laid into it while it hangs over Nauvis (a stand-in for launches). ARGS hub=PLATFORM
for _, p in pairs(game.forces.player.platforms) do if p.name == ARGS.kv.hub and p.hub and p.space_location and p.space_location.name == "nauvis" then local o = {}
  for _, s in pairs(p.hub.get_logistic_sections().sections) do for i = 1, s.filters_count do local f = s.get_slot(i) if f.value and (f.min or 0) > 0 and prototypes.item[f.value.name] then
    local miss = f.min - p.hub.get_item_count(f.value.name) if miss > 0 then o[#o + 1] = f.value.name .. " " .. p.hub.insert{name = f.value.name, count = miss} end end end end
  rcon.print("sent up: " .. table.concat(o, ", ")) end end

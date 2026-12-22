-- game --file lab/find.lua SURFACE ITEM...: who holds it, and how long the freshest has left
local s = game.surfaces[ARGS.words[1]] local o = {}
for i = 2, #ARGS.words do local n = ARGS.words[i] local by = {}
  for _, e in pairs(s.find_entities_filtered{force = "player"}) do local ok, c = pcall(function() return e.get_item_count(n) end)
    if ok and c > 0 then local k = e.name if e.type == "logistic-container" or e.type == "assembling-machine" then k = k .. "@" .. math.floor(e.position.x) .. "," .. math.floor(e.position.y) end by[k] = (by[k] or 0) + c end end
  local lie = #s.find_entities_filtered{type = "item-entity"}
  o[#o + 1] = n .. ": " .. serpent.line(by) .. " lying(all) " .. lie end
rcon.print(string.format("%.3f h ", game.tick / 216000) .. table.concat(o, " | "))

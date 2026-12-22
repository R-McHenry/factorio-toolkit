-- a bench only: game --file lab/restock.lua SURFACE ITEM=N ...: things into the dock's chests, so that a long play does not run dry
local s, o = game.surfaces[ARGS.words[1]], {}
for k, v in pairs(ARGS.kv) do local n = tonumber(v)
  for _, c in pairs(s.find_entities_filtered{name = "passive-provider-chest"}) do if n > 0 then n = n - c.insert{name = k, count = n} end end
  o[#o + 1] = k .. (n > 0 and (" " .. n .. " left over") or " in") end
rcon.print(s.name .. ": " .. table.concat(o, ", "))

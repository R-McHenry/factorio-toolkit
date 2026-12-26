-- the bench only: what the plan brings to Gleba by hand and by spider: eggs and nutrients into the chambers and rocket fuel into the towers
local s = game.surfaces.gleba local n, z = 0, {}
for _, e in pairs(s.find_entities_filtered{name = "biochamber"}) do local r = e.get_recipe() r = r and r.name or "?" z[r] = (z[r] or 0) + 1
  e.get_fuel_inventory().insert{name = "nutrients", count = 20} if r == "pentapod-egg" then e.insert{name = "pentapod-egg", count = 5} e.insert{name = "nutrients", count = 60} end if r == "nutrients-from-bioflux" then e.insert{name = "bioflux", count = 10} end end
for _, e in pairs(s.find_entities_filtered{name = "heating-tower"}) do n = n + e.get_fuel_inventory().insert{name = "rocket-fuel", count = 30} end
rcon.print(serpent.line(z) .. " fuel " .. n)

-- bench only: the pad by the labs filled up with the packs that take a ship's round to come
local p = game.surfaces.nauvis.find_entities_filtered{name = "cargo-landing-pad"}[1]
local i, o = p.get_inventory(1), {}
i.remove{name = "spoilage", count = 5000}
for n, k in pairs{["agricultural-science-pack"] = 1200, ["cryogenic-science-pack"] = 1500, ["metallurgic-science-pack"] = 1000, ["electromagnetic-science-pack"] = 1000, ["space-science-pack"] = 1000} do
  local have = p.get_item_count(n)
  if have < k then o[#o + 1] = n .. " +" .. i.insert{name = n, count = k - have} end
end
for _, l in pairs(game.surfaces.nauvis.find_entities_filtered{name = "lab"}) do
  local k = l.get_item_count("utility-science-pack")
  if k < 10 then l.insert{name = "utility-science-pack", count = 20} end
end
rcon.print(table.concat(o, " "))

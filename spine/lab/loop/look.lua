-- bench only: keeps iron in the requester; prints what the ring holds and what came of it
local s, n = game.surfaces.loopbench, {}
for _, b in pairs(s.find_entities_filtered{type = "transport-belt"}) do for i = 1, 2 do for _, c in pairs(b.get_transport_line(i).get_contents()) do n[c.name] = (n[c.name] or 0) + c.count end end end
local out = {"t" .. game.tick}
for k, v in pairs(n) do out[#out + 1] = "ring " .. k .. "=" .. v end
for _, m in pairs(s.find_entities_filtered{type = "assembling-machine"}) do out[#out + 1] = m.get_recipe().name .. " made " .. m.products_finished .. " st" .. m.status end
for _, c in pairs(s.find_entities_filtered{type = "logistic-container"}) do
  if c.name:find("requester") then c.insert{name = "iron-plate", count = 200} end
  for _, i in pairs(c.get_inventory(1).get_contents()) do out[#out + 1] = c.name .. " " .. i.name .. "=" .. i.count end end
rcon.print(table.concat(out, "  "))

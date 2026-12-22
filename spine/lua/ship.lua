-- what the machines of a ship do. ARGS: surface
local s = game.surfaces[ARGS.words[1]]
local names = {}
for k, v in pairs(defines.entity_status) do names[v] = k end
local seen = {}
for _, e in pairs(s.find_entities_filtered{type = {"assembling-machine", "furnace", "reactor", "boiler", "generator", "thruster", "ammo-turret", "asteroid-collector", "storage-tank", "inserter"}}) do
  local k = e.name .. " " .. (e.status and names[e.status] or "-")
  if e.type == "reactor" or e.type == "boiler" then k = k .. " " .. math.floor(e.temperature or 0) end
  if e.type == "storage-tank" then k = k .. serpent.line(e.get_fluid_contents()) end
  seen[k] = seen[k] or {}
  table.insert(seen[k], math.floor(e.position.x) .. "," .. math.floor(e.position.y))
end
for k, v in pairs(seen) do rcon.print(k .. " x" .. #v .. " " .. table.concat(v, " ", 1, math.min(#v, 6))) end
local ring = {}
for _, b in pairs(s.find_entities_filtered{type = {"transport-belt", "underground-belt"}}) do
  if b.position.y ~= -9.5 then for i = 1, 2 do for _, c in pairs(b.get_transport_line(i).get_contents()) do ring[c.name] = (ring[c.name] or 0) + c.count end end end
end
rcon.print("ring " .. serpent.line(ring))

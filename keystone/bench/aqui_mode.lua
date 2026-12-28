-- the bench only. ARGS: X0 Y0 X1 Y1 WHAT [ITEM] [N]: cut ITEM (its endless chests give nothing) | give ITEM | towers N (robots
-- lay N rocket fuel in every tower) | freeze (every heat buffer to 15 degrees)
local s = game.planets.aquilo.surface
local w = ARGS.words
local area = {{tonumber(w[1]), tonumber(w[2])}, {tonumber(w[3]), tonumber(w[4])}}
if w[5] == "cut" or w[5] == "give" then
  storage.cut = storage.cut or {}
  for _, c in pairs(s.find_entities_filtered{area = area, name = "infinity-chest"}) do
    local f = c.get_infinity_container_filter(1)
    if w[5] == "cut" and f and f.name == w[6] then storage.cut[c.unit_number] = w[6] c.set_infinity_container_filter(1, nil) c.get_inventory(1).clear()
    elseif w[5] == "give" and storage.cut[c.unit_number] == w[6] then c.set_infinity_container_filter(1, {name = w[6], count = 100, mode = "exactly"}) end
  end
elseif w[5] == "poweroff" then
  storage.power = {}
  for _, e in pairs(s.find_entities_filtered{area = area, name = "electric-energy-interface"}) do storage.power[#storage.power + 1] = e.position e.destroy() end
elseif w[5] == "poweron" then
  for _, p in ipairs(storage.power) do s.create_entity{name = "electric-energy-interface", position = p, force = game.forces.player} end
elseif w[5] == "towers" then
  for _, e in pairs(s.find_entities_filtered{area = area, name = "heating-tower"}) do e.get_fuel_inventory().insert{name = "rocket-fuel", count = tonumber(w[6])} end
elseif w[5] == "freeze" then
  for _, e in pairs(s.find_entities_filtered{area = area, name = {"heat-pipe", "heating-tower", "heat-exchanger", "heat-interface"}}) do e.temperature = 15 end
end
rcon.print(table.concat(w, " ", 5) .. " at tick " .. game.tick)

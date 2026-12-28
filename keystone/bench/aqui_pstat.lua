-- the bench only. ARGS: X Y of power blocks. One line each.
local s = game.planets.aquilo.surface
local out = {"tick=" .. game.tick}
for _, w in ipairs(ARGS.words) do
  local X, Y = w:match("(-?%d+),(-?%d+)") X, Y = tonumber(X), tonumber(Y)
  local area = {{X - 12, Y - 8}, {X + 50, Y + 30}}
  local tw, hx, gen, cold, n, frozen, water, sf, ice, store = {}, {}, 0, 0, 0, 0, 0, 0, 0, {}
  for _, e in pairs(s.find_entities_filtered{area = area}) do
    if e.name == "heating-tower" then tw[#tw + 1] = math.floor(e.temperature) sf = sf + e.get_fuel_inventory().get_item_count()
    elseif e.name == "heat-exchanger" then hx[#hx + 1] = math.floor(e.temperature)
    elseif e.name == "steam-turbine" then gen = gen + e.energy_generated_last_tick * 60 / 1e6
    elseif e.name == "chemical-plant" then water = water + e.products_finished * 20
    elseif e.name == "steel-chest" then ice = ice + e.get_item_count("ice") store[#store + 1] = e.get_item_count("rocket-fuel") + e.get_item_count("solid-fuel") end
    local t = e.type
    if t ~= "heat-pipe" and t ~= "electric-pole" and t ~= "solar-panel" and t ~= "accumulator" and t ~= "electric-energy-interface" and t ~= "container" and t ~= "infinity-container" and t ~= "loader-1x1" and t ~= "loader" and t ~= "reactor" and e.name ~= "heat-exchanger" then
      n = n + 1 if e.frozen then frozen = frozen + 1 end end
  end
  local pole = s.find_entities_filtered{area = area, name = "medium-electric-pole"}[1]
  local load = s.find_entities_filtered{area = area, name = "electric-energy-interface"}[1]
  local acc = 0 for _, e in pairs(s.find_entities_filtered{area = area, name = "accumulator"}) do acc = acc + e.energy end
  out[#out + 1] = string.format("towers=%s hx=%s turbines=%.2fMW load_in=%s frozen=%d/%d water=%d accu=%.0fMJ reserve=" .. table.concat(store, "/") .. " fuel_in_towers=%d ice_left=%d daytime=%.2f",
    table.concat(tw, "/"), table.concat(hx, "/"), gen, load and string.format("%.2f", load.energy / math.max(1, load.electric_buffer_size)) or "-", frozen, n, water, acc / 1e6, sf, ice, s.daytime)
end
rcon.print(table.concat(out, "\n"))
local st = game.forces.player.get_fluid_production_statistics(s)
local fu = game.forces.player.get_item_production_statistics(s)
rcon.print("burnt rocket-fuel=" .. fu.get_output_count("rocket-fuel") .. " solid=" .. fu.get_output_count("solid-fuel") .. " steam=" .. math.floor(st.get_output_count("steam")) .. " water_used=" .. math.floor(st.get_output_count("water")))

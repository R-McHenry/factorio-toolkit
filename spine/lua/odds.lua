-- The last pieces of a ship, asked for by name in its hub's own request screen. A silo flies what a platform's ghosts want mixed, as long as that fills a rocket; the last kind it
-- leaves lying until the store holds a whole rocket of it: ten collectors for four, twenty bays for five. Over Nauvis, for each ship: the heavy kinds its ghosts still want, and
-- all of them once what is left weighs less than one rocket; four of a kind or all of it make a load. Nothing left to build, nothing asked.
for _, p in pairs(game.forces.player.platforms) do
  if p.hub and p.space_location and p.space_location.name == "nauvis" then
    local want, load = {}, 0
    for _, g in pairs(p.surface.find_entities_filtered{type = "entity-ghost"}) do
      local item = g.ghost_prototype.items_to_place_this[1]
      want[item.name] = (want[item.name] or 0) + item.count
      load = load + item.count * prototypes.item[item.name].weight
    end
    local point, name = p.hub.get_logistic_sections(), "odds-" .. p.name
    local sec
    for _, s in pairs(point.sections) do if s.is_manual and s.group == name then sec = s end end
    sec = sec or point.add_section(name)
    for i = sec.filters_count, 1, -1 do sec.clear_slot(i) end
    local i, said = 0, {}
    for item, count in pairs(want) do
      if load < 1e6 or prototypes.item[item].weight >= 1e5 then
        i = i + 1
        sec.set_slot(i, {value = {type = "item", name = item, quality = "normal", comparator = "="}, min = count, import_from = "nauvis", minimum_delivery_count = math.min(count, 4)})
        said[i] = item .. "=" .. count
      end
    end
    if i > 0 then rcon.print(p.name .. " asks for " .. table.concat(said, " ")) end
  end
end

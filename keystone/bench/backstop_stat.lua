-- the bench only. ARGS: draw N NAME...  (N tenths of the outlet belt let through, 10 = open)  |  (none) one line a rig:
-- tick, delivered (items counted at the drain), iron held (ore-equivalents in the row and its belts, sensor to gate),
-- products finished, gate state
local s = game.surfaces.nauvis
if ARGS and ARGS.words[1] == "draw" then
  local n = tonumber(ARGS.words[2])
  for i = 3, #ARGS.words do
    local r = storage.rig[ARGS.words[i]]
    r.gate.get_or_create_control_behavior().circuit_condition = {first_signal = {type = "virtual", name = "signal-C"}, comparator = "<", constant = n}
  end
  rcon.print("draw " .. n) return
end
local worth = {["iron-ore"] = 1, ["iron-plate"] = 1, ["steel-plate"] = 5}
local names = {} for k in pairs(storage.rig) do names[#names + 1] = k end table.sort(names)
for _, name in ipairs(names) do
  local r = storage.rig[name]
  -- the row, its sensor and gate, and the belt left beyond the outlet up to the draw
  local area = {{r.x - r.west - (r.L or 18), r.y}, {r.x + r.w, r.y + r.h + 0.9}}
  local held, made, ore_in_furn, out_in_furn = 0, 0, 0, 0
  for _, e in pairs(s.find_entities_filtered{area = area}) do
    if e.type == "furnace" then
      made = made + e.products_finished
      for i, inv in ipairs({e.get_inventory(defines.inventory.crafter_input), e.get_output_inventory()}) do
        for _, c in pairs(inv.get_contents()) do
          held = held + c.count * (worth[c.name] or 0)
          if i == 2 then out_in_furn = out_in_furn + c.count else ore_in_furn = ore_in_furn + c.count end
        end
      end
      if e.is_crafting() then
        local rec = e.get_recipe() or e.previous_recipe.name
        rec = type(rec) == "string" and rec or (type(rec.name) == "string" and rec.name or rec.name.name)
        held = held + (rec == "steel-plate" and 5 or 1)
      end
    elseif e.type == "transport-belt" or e.type == "underground-belt" or e.type == "splitter" then
      for i = 1, e.get_max_transport_line_index() do
        for _, c in pairs(e.get_transport_line(i).get_contents()) do held = held + c.count * (worth[c.name] or 0) end
      end
    elseif e.type == "inserter" then
      local h = e.held_stack if h.valid_for_read then held = held + h.count * (worth[h.name] or 0) end
    end
  end
  local got = 0
  for _, sg in pairs(r.tot.get_signals(defines.wire_connector_id.combinator_output_green) or {}) do got = got + sg.count end
  rcon.print(string.format("%s t=%d got=%d held=%d made=%d outslots=%d", name, game.tick, got, held, made, out_in_furn))
end

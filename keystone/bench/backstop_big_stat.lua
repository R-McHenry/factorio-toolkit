-- the bench only. ARGS: draw PCT  (100: take all; else PCT % of the block's full rate) | stat
-- stat: NAME t= got:ITEM= ... plates= (iron and copper plates lying in the block and its belts to the draw) plastic=
local s = game.surfaces.nauvis
if ARGS.words[1] == "draw" then
  local p = tonumber(ARGS.words[2])
  for _, r in pairs(storage.rig) do
    for _, o in pairs(r.outs) do
      o.gate.get_or_create_control_behavior().circuit_condition = {first_signal = {type = "virtual", name = "signal-C"}, comparator = "<",
        constant = p >= 100 and 1000 or math.floor(o.full * p / 100 + 0.5)}
    end
  end
  rcon.print("draw " .. p) return
end
local worth = {["iron-plate"] = 1, ["copper-plate"] = 1, ["iron-gear-wheel"] = 2, ["copper-cable"] = 0.5, ["electronic-circuit"] = 2.5,
  ["advanced-circuit"] = 7, ["steel-plate"] = 5, ["engine-unit"] = 9, ["pipe"] = 1, ["inserter"] = 5.5, ["transport-belt"] = 1.5,
  ["automation-science-pack"] = 3, ["logistic-science-pack"] = 7, ["chemical-science-pack"] = 15}
local plastic_in = {["plastic-bar"] = 1, ["advanced-circuit"] = 2, ["chemical-science-pack"] = 3}
local names = {} for k in pairs(storage.rig) do names[#names + 1] = k end table.sort(names)
for _, name in ipairs(names) do
  local r = storage.rig[name]
  local plates, plastic, packs = 0, 0, {}
  local function add(item, n)
    plates = plates + n * (worth[item] or 0) plastic = plastic + n * (plastic_in[item] or 0)
    packs[item] = (packs[item] or 0) + n
  end
  for _, e in pairs(s.find_entities_filtered{area = {{r.x - r.west - 18, r.y}, {r.x + r.w, r.y + r.h}}}) do
    if e.type == "assembling-machine" then
      for _, inv in ipairs({e.get_inventory(defines.inventory.crafter_input), e.get_output_inventory()}) do
        for _, c in pairs(inv.get_contents()) do add(c.name, c.count) end
      end
      if e.is_crafting() and e.get_recipe() then for _, ing in pairs(e.get_recipe().ingredients) do add(ing.name, ing.amount) end end
    elseif e.type == "transport-belt" or e.type == "underground-belt" or e.type == "splitter" then
      for i = 1, e.get_max_transport_line_index() do
        for _, c in pairs(e.get_transport_line(i).get_contents()) do add(c.name, c.count) end
      end
    elseif e.type == "inserter" then
      local h = e.held_stack if h.valid_for_read then add(h.name, h.count) end
    end
  end
  local o = {name, "t=" .. game.tick}
  for _, ou in pairs(r.outs) do
    for _, sg in pairs(ou.tot.get_signals(defines.wire_connector_id.combinator_output_green) or {}) do
      if sg.signal.type ~= "virtual" then o[#o + 1] = "got:" .. sg.signal.name .. "=" .. sg.count end
    end
  end
  o[#o + 1] = "plates=" .. math.floor(plates) o[#o + 1] = "plastic=" .. plastic
  for k, v in pairs(packs) do o[#o + 1] = "lie:" .. k .. "=" .. v end
  rcon.print(table.concat(o, " "))
end

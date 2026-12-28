-- reading only. ARGS: NAME:X0,Y0,X1,Y1 ... one line each:
--   made: crafts finished by recipe (a crafts x its yield = items); st: foundry states; held: what lies in the foundries (ore, calcite:
--   total and the most in one), molten in the block's pipes and tanks, plates and steel and ore and calcite lying on its belts; net: watts
local s = game.surfaces.nauvis
local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
for _, word in ipairs(ARGS.words) do
  local name, x0, y0, x1, y1 = word:match("^(%w+):(-?%d+),(-?%d+),(-?%d+),(-?%d+)$")
  local area = {{tonumber(x0), tonumber(y0)}, {tonumber(x1), tonumber(y1)}}
  local made, st, held, most, belt = {}, {}, {}, {}, {}
  for _, e in pairs(s.find_entities_filtered{area = area, name = "foundry"}) do
    local r = e.get_recipe() local k = r and r.name or "?"
    made[k] = (made[k] or 0) + e.products_finished
    local q = sn[e.status] or "?" st[q] = (st[q] or 0) + 1
    for i = 1, #e.get_inventory(defines.inventory.crafter_input) do
      local c = e.get_inventory(defines.inventory.crafter_input)[i]
      if c.valid_for_read then held[c.name] = (held[c.name] or 0) + c.count most[c.name] = math.max(most[c.name] or 0, c.count) end
    end
    for i = 1, #e.get_inventory(defines.inventory.crafter_output) do
      local c = e.get_inventory(defines.inventory.crafter_output)[i]
      if c.valid_for_read then held["out_" .. c.name] = (held["out_" .. c.name] or 0) + c.count end
    end
  end
  for _, e in pairs(s.find_entities_filtered{area = area, type = "transport-belt"}) do
    for i = 1, 2 do for _, c in pairs(e.get_transport_line(i).get_contents()) do belt[c.name] = (belt[c.name] or 0) + c.count end end
  end
  local fluid = 0
  for _, e in pairs(s.find_entities_filtered{area = area, type = {"pipe", "pipe-to-ground", "storage-tank"}}) do
    for _, a in pairs(e.get_fluid_contents()) do fluid = fluid + a end
  end
  local out = {name, "tick=" .. game.tick}
  for k, v in pairs(made) do out[#out + 1] = "made." .. k .. "=" .. v end
  for k, v in pairs(st) do out[#out + 1] = "st." .. k .. "=" .. v end
  for k, v in pairs(held) do out[#out + 1] = "held." .. k .. "=" .. v end
  for k, v in pairs(most) do out[#out + 1] = "most." .. k .. "=" .. v end
  for k, v in pairs(belt) do out[#out + 1] = "belt." .. k .. "=" .. v end
  out[#out + 1] = "pipes=" .. math.floor(fluid)
  local p = s.find_entities_filtered{area = area, name = "medium-electric-pole"}
  local nets = {} local draw = 0
  for _, q in pairs(p) do
    local id = q.electric_network_id
    if id and not nets[id] then nets[id] = true
      local st_ = q.electric_network_statistics
      for n, _ in pairs(st_.input_counts) do draw = draw + st_.get_flow_count{name = n, category = "input", precision_index = defines.flow_precision_index.one_minute, count = false} end
    end
  end
  local n = 0 for _ in pairs(nets) do n = n + 1 end
  out[#out + 1] = "nets=" .. n
  out[#out + 1] = "MW=" .. string.format("%.1f", draw * 60 / 1e6)
  rcon.print(table.concat(out, " "))
end

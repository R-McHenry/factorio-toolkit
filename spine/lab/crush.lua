-- a ship's collectors, crushers and furnaces, and what lies on its belts: lab/crush.lua NAME
for _, p in pairs(game.forces.player.platforms) do if p.name == ARGS.words[1] then
  local s, st = p.surface, {}
  for k, v in pairs(defines.entity_status) do st[v] = k end
  for _, e in pairs(s.find_entities_filtered{name = {"crusher", "asteroid-collector", "electric-furnace", "assembling-machine-2", "chemical-plant"}}) do
    local r = e.type == "assembling-machine" and e.get_recipe()
    rcon.print(e.name .. " " .. e.position.x .. "," .. e.position.y .. " " .. (r and r.name or "") .. " " .. (st[e.status] or "?") .. " made " .. ((e.type == "assembling-machine" or e.type == "furnace") and e.products_finished or serpent.line(e.get_output_inventory().get_contents())))
  end
  local o = {}
  for _, b in pairs(s.find_entities_filtered{type = {"transport-belt", "underground-belt"}}) do for i = 1, 2 do for _, c in pairs(b.get_transport_line(i).get_contents()) do o[c.name] = (o[c.name] or 0) + c.count end end end
  rcon.print(serpent.line(o))
  for _, e in pairs(s.find_entities_filtered{type = "inserter", area = {{-12, -13}, {12, -8}}}) do if e.position.y < -8 and e.held_stack.valid_for_read then rcon.print("hand " .. e.position.x .. "," .. e.position.y .. " holds " .. e.held_stack.name) end end
end end

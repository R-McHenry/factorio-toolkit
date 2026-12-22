-- status of everything on a surface. ARGS: surface
local s = game.surfaces[ARGS.words[1]]
local names = {}
for k, v in pairs(defines.entity_status) do names[v] = k end
for _, e in pairs(s.find_entities_filtered{type = {"inserter", "assembling-machine", "furnace", "asteroid-collector", "solar-panel"}}) do
  local h = e.type == "inserter" and e.held_stack.valid_for_read and e.held_stack.name or ""
  local cb = e.type == "inserter" and e.get_control_behavior()
  if e.type ~= "solar-panel" then rcon.print(e.name .. " " .. e.position.x .. "," .. e.position.y .. " " .. (names[e.status] or "?") .. " " .. h .. " " .. (cb and cb.circuit_condition and serpent.line(cb.circuit_condition.first_signal and cb.circuit_condition.first_signal.name) or "") .. (cb and tostring(cb.disabled) or "")) end
end

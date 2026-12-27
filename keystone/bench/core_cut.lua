-- the bench only: the plastic block's coal cut and given back: the last belt before the plastic block's coal port is wired
-- to an empty combinator with a condition that never holds (cut), or unwired (back). ARGS: cut|back X Y
local s, F = game.surfaces.nauvis, game.forces.player
local e = s.find_entities_filtered{position = {tonumber(ARGS.words[2]) + .5, tonumber(ARGS.words[3]) + .5}, type = "transport-belt"}[1]
assert(e, "no belt")
local cb = e.get_or_create_control_behavior()
if ARGS.words[1] == "cut" then
  local k = s.create_entity{name = "constant-combinator", position = {100.5, 300.5}, force = F}
  cb.circuit_enable_disable = true
  cb.circuit_condition = {first_signal = {type = "virtual", name = "signal-T"}, comparator = ">", constant = 1}
  assert(e.get_wire_connector(defines.wire_connector_id.circuit_red, true).connect_to(k.get_wire_connector(defines.wire_connector_id.circuit_red, true), false))
else
  cb.circuit_enable_disable = false
end
rcon.print(ARGS.words[1] .. " at " .. e.position.x .. "," .. e.position.y)

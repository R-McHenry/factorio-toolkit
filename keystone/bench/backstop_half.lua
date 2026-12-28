-- the bench only: in a plates row with the splitter backstop, the gate moved off the whole feed onto the branch of the upper
-- ore belt alone (head cell 2,3), so half the row runs on. ARGS: NAME
local s = game.surfaces.nauvis
local r = storage.rig[ARGS.words[1]]
local gate = s.find_entities_filtered{position = {r.x - 0.5, r.y + 4.5}}[1]
local half = s.find_entities_filtered{position = {r.x + 2.5, r.y + 3.5}, type = "transport-belt"}[1]
local R = defines.wire_connector_id.circuit_red
local gcb = gate.get_or_create_control_behavior()
local hcb = half.get_or_create_control_behavior()
hcb.circuit_enable_disable = true
hcb.circuit_condition = gcb.circuit_condition
assert(half.get_wire_connector(R, true).connect_to(gate.get_wire_connector(R, true), false))
gcb.circuit_enable_disable = false
rcon.print(ARGS.words[1] .. " half")

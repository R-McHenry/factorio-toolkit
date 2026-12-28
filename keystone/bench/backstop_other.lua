-- the bench only: in a plates row pasted with its backstop, the splitter sensor changed for one of the other two.
-- ARGS: NAME hold|express|pulse (the rig NAME already there)
--   hold     one tile of the outlet belt read plainly, gate open while < 8
--   express  the same on a faster tile, gate open while < 7
--   pulse    a tile in pulse and one in hold, one decider counting down while nothing passes and something lies; open while > -60
local s = game.surfaces.nauvis
local r = storage.rig[ARGS.words[1]]
local mode = ARGS.words[2]
local R, G = defines.wire_connector_id.circuit_red, defines.wire_connector_id.circuit_green
local CI_R, CI_G = defines.wire_connector_id.combinator_input_red, defines.wire_connector_id.combinator_input_green
local CO_R, CO_G = defines.wire_connector_id.combinator_output_red, defines.wire_connector_id.combinator_output_green
local x, oy = r.x - 3, r.y + 6.5
for _, e in pairs(s.find_entities_filtered{area = {{x, r.y + 5}, {r.x, r.y + 7}}, type = {"splitter", "transport-belt"}}) do e.destroy() end
local t = {}
for i = 0, 2 do
  local name = (mode == "express" and i == 1) and "express-transport-belt" or "fast-transport-belt"
  t[i] = assert(s.create_entity{name = name, position = {x + i + 0.5, oy}, direction = 12, force = "player"})
end
local gate = s.find_entities_filtered{position = {r.x - 0.5, r.y + 4.5}}[1]
local function read(e, m) local cb = e.get_or_create_control_behavior() cb.read_contents = true cb.read_contents_mode = defines.control_behavior.transport_belt.content_read_mode[m] end
local function wire(a, ai, b, bi) assert(a.get_wire_connector(ai, true).connect_to(b.get_wire_connector(bi, true), false)) end
local cb = gate.get_or_create_control_behavior()
local iron = {type = "item", name = "iron-plate"}
if mode == "pulse" then
  read(t[1], "pulse") read(t[0], "hold")
  local d = assert(s.create_entity{name = "decider-combinator", position = {r.x - 4.5, r.y + 11}, direction = 8, force = "player"})
  local T = {type = "virtual", name = "signal-T"}
  d.get_or_create_control_behavior().parameters = {conditions = {
      {first_signal = iron, comparator = "=", constant = 0, first_signal_networks = {red = true, green = false}},
      {first_signal = iron, comparator = ">", constant = 0, first_signal_networks = {red = false, green = true}, compare_type = "and"}},
    outputs = {{signal = T, copy_count_from_input = true}, {signal = T, copy_count_from_input = false, constant = -1}}}
  wire(t[1], R, d, CI_R) wire(t[0], G, d, CI_G) wire(d, CO_G, d, CI_G) wire(d, CO_R, gate, R)
  cb.circuit_condition = {first_signal = T, comparator = ">", constant = -60}
else
  read(t[1], "hold") wire(t[1], R, gate, R)
  cb.circuit_condition = {first_signal = iron, comparator = "<", constant = mode == "express" and 7 or 8}
end
rcon.print(ARGS.words[1] .. " now " .. mode)

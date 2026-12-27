-- the bench only: after the paste. Five coal in each of the plant's three pilot boilers (the only thing given), and the
-- core's flow counters: each an arithmetic combinator reading a belt's pulses, on poles joined to the main grid by one wire.
-- ARGS: count:LABEL:X:Y
local s, F = game.surfaces.nauvis, game.forces.player
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name .. " " .. t.position[1] .. "," .. t.position[2]) return e end
local R = defines.wire_connector_id.circuit_red
local CI, CIG = defines.wire_connector_id.combinator_input_red, defines.wire_connector_id.combinator_input_green
local COG = defines.wire_connector_id.combinator_output_green
local function wire(a, ai, b, bi) assert(a.get_wire_connector(ai, true).connect_to(b.get_wire_connector(bi, true), false)) end
local lit = 0
for _, b in ipairs(s.find_entities_filtered{name = "boiler", area = {{356, -192}, {370, -176}}}) do
  lit = lit + b.get_fuel_inventory().insert{name = "coal", count = 5}
end
local main = s.find_entities_filtered{position = {163.5, -191.5}, type = "electric-pole"}[1]
local first
for py = 418, 448, 3 do for px = -22, -4, 6 do
  local p = ent{name = "medium-electric-pole", position = {px + .5, py + .5}}
  first = first or p
end end
assert(main.get_wire_connector(defines.wire_connector_id.pole_copper, true).connect_to(first.get_wire_connector(defines.wire_connector_id.pole_copper, true), false))
storage.core = {count = {}}
local n = 0
for _, w in ipairs(ARGS.words) do
  local f = {} for p in w:gmatch("[^:]+") do f[#f + 1] = p end
  local label, x, y = f[2], tonumber(f[3]), tonumber(f[4])
  local belt = s.find_entities_filtered{position = {x + .5, y + .5}, type = {"transport-belt", "underground-belt", "splitter"}}[1]
  for _ = 1, 30 do if not belt or belt.type == "transport-belt" then break end
    if belt.type == "underground-belt" and belt.belt_to_ground_type == "input" then belt = belt.underground_belt_neighbour else belt = belt.belt_neighbours.outputs[1] end end
  if belt and belt.type == "transport-belt" then
    local cb = belt.get_or_create_control_behavior()
    cb.read_contents = true
    cb.read_contents_mode = defines.control_behavior.transport_belt.content_read_mode.pulse
    cb.circuit_enable_disable = false
    n = n + 1
    local m = ent{name = "arithmetic-combinator", position = {(n % 9) * 2 - 21.5, 420 + 3 * math.floor(n / 9)}}
    m.get_or_create_control_behavior().parameters = {first_signal = {type = "virtual", name = "signal-each"}, second_constant = 0, operation = "+", output_signal = {type = "virtual", name = "signal-each"}}
    wire(belt, R, m, CI)
    wire(m, COG, m, CIG)
    storage.core.count[label] = m
  else rcon.print("no belt to count " .. label .. " " .. x .. "," .. y) end
end
rcon.print("coal given " .. lit .. ", counters " .. n)

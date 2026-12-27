-- the bench only (second eastern iron over phase one), after whole_setup.lua and whole_feed.lua: more counters of belt
-- pulses, as whole_feed.lua makes them, added to storage.core.count. ARGS: count:LABEL:X:Y
local s, F = game.surfaces.nauvis, game.forces.player
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name) return e end
local R = defines.wire_connector_id.circuit_red
local CI = defines.wire_connector_id.combinator_input_red
local COG, CIG = defines.wire_connector_id.combinator_output_green, defines.wire_connector_id.combinator_input_green
local function wire(a, ai, b, bi) assert(a.get_wire_connector(ai, true).connect_to(b.get_wire_connector(bi, true), false)) end
local n = table_size(storage.core.count)
for _, w in ipairs(ARGS.words) do
  local f = {} for p in w:gmatch("[^:]+") do f[#f + 1] = p end
  local label, x, y = f[2], tonumber(f[3]), tonumber(f[4])
  local belt = s.find_entities_filtered{position = {x + .5, y + .5}, type = "transport-belt"}[1]
  if belt then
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
    rcon.print("counter " .. label)
  else rcon.print("NO BELT for " .. label .. " " .. x .. "," .. y) end
end

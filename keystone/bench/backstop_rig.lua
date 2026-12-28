-- the bench only: feed and drain a smelter row. ARGS: NAME X,Y plates|steel WEST  (X,Y where the row stands, WEST 3 with a backstop, else 0)
-- ARGS 5 (optional): the belt left beyond the outlet, default 18 tiles. Inputs from endless chests. The outlet runs on west, through a clocked tile (the draw: storage.rig[NAME].set)
-- and a counting tile, into a chest that voids.
local s, F = game.surfaces.nauvis, game.forces.player
local name = ARGS.words[1]
local x, y = ARGS.words[2]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local kind, west = ARGS.words[3], tonumber(ARGS.words[4])
F.technologies["steel-processing"].researched = true
local px = x - west
local L = tonumber(ARGS.words[5] or "18")
local R, G = defines.wire_connector_id.circuit_red, defines.wire_connector_id.circuit_green
local function mk(n, mx, my, d, extra)
  local t = {name = n, position = {mx, my}, direction = d or 0, force = F}
  for k, v in pairs(extra or {}) do t[k] = v end
  return assert(s.create_entity(t), n .. " " .. mx .. "," .. my)
end
local inputs = kind == "plates" and {{"iron-ore", 4}, {"coal", 8}} or {{"iron-ore", 4}, {"coal", 8}}
for _, p in ipairs(inputs) do
  local by = y + p[2] + 0.5
  for k = 1, 3 do mk("fast-transport-belt", px - k + 0.5, by, 4) end
  mk("fast-loader", px - 4, by, 4, {type = "output"})
  mk("infinity-chest", px - 5.5, by).set_infinity_container_filter(1, {name = p[1], count = 100, mode = "at-least"})
end
local oy = y + (kind == "plates" and 6 or 11) + 0.5
for k = 1, L do mk("fast-transport-belt", px - k + 0.5, oy, 12) end
local gate = mk("fast-transport-belt", px - L - 1 + 0.5, oy, 12)
local meter = mk("fast-transport-belt", px - L - 2 + 0.5, oy, 12)
mk("fast-transport-belt", px - L - 3 + 0.5, oy, 12)
mk("express-loader", px - L - 4, oy, 12, {type = "input"})
mk("infinity-chest", px - L - 5.5, oy).remove_unfiltered_items = true
mk("electric-energy-interface", px - L - 8, oy + 1.5)
mk("substation", px - L, oy + 3)
mk("substation", px - 6, y + 6)
if L > 18 then mk("electric-energy-interface", px - 7, y + 1.5) end
mk("medium-electric-pole", x - 3.5, y + 2.5)
if kind == "steel" then mk("medium-electric-pole", x - 3.5, y + 9.5) mk("electric-energy-interface", px - 8, y + 16) end
local function v(n) return {type = "virtual", name = "signal-" .. n} end
local clock = mk("decider-combinator", px - L - 1 + 0.5, oy + 2, 8)
clock.get_or_create_control_behavior().parameters = {conditions = {{first_signal = v("C"), comparator = "<", constant = 9}},
  outputs = {{signal = v("C"), copy_count_from_input = true}, {signal = v("C"), copy_count_from_input = false}}}
assert(clock.get_wire_connector(defines.wire_connector_id.combinator_output_green, true).connect_to(clock.get_wire_connector(defines.wire_connector_id.combinator_input_green, true), false))
assert(clock.get_wire_connector(defines.wire_connector_id.combinator_output_red, true).connect_to(gate.get_wire_connector(R, true), false))
local gcb = gate.get_or_create_control_behavior()
gcb.circuit_enable_disable = true
gcb.circuit_condition = {first_signal = v("C"), comparator = "<", constant = 10}
local mcb = meter.get_or_create_control_behavior()
mcb.read_contents = true mcb.read_contents_mode = defines.control_behavior.transport_belt.content_read_mode.pulse
local tot = mk("arithmetic-combinator", px - L - 2 + 0.5, oy + 2, 8)
tot.get_or_create_control_behavior().parameters = {first_signal = v("each"), operation = "+", second_constant = 0, output_signal = v("each")}
assert(tot.get_wire_connector(defines.wire_connector_id.combinator_output_green, true).connect_to(tot.get_wire_connector(defines.wire_connector_id.combinator_input_green, true), false))
assert(meter.get_wire_connector(R, true).connect_to(tot.get_wire_connector(defines.wire_connector_id.combinator_input_red, true), false))
storage.rig = storage.rig or {}
storage.rig[name] = {x = x, y = y, west = west, L = L, kind = kind, gate = gate, tot = tot, w = kind == "plates" and 6 + 6 * 8 or 7 + 6 * 8, h = kind == "plates" and 13 or 21}
rcon.print(name .. " fed")

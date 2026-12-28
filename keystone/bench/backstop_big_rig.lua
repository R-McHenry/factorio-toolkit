-- the bench only: feed, draw and count a RedCircuits or Science block. ARGS: NAME X,Y red|science WEST PATH.. (WEST 3 with a
-- backstop, else 0). Inputs from endless chests. Each outlet runs 18 tiles west, through a clocked tile (the draw), a
-- counting tile, into a chest that voids.
local s, F = game.surfaces.nauvis, game.forces.player
local name = ARGS.words[1]
local x, y = ARGS.words[2]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local kind, west = ARGS.words[3], tonumber(ARGS.words[4])
for _, t in ipairs({"automation-science-pack", "logistic-science-pack", "chemical-science-pack", "engine", "advanced-circuit", "electronics", "steel-processing", "automation-2", "logistics-2", "fluid-handling"}) do F.technologies[t].researched = true end
local R, G = defines.wire_connector_id.circuit_red, defines.wire_connector_id.circuit_green
local function mk(n, mx, my, d, extra)
  local t = {name = n, position = {mx, my}, direction = d or 0, force = F}
  for k, v in pairs(extra or {}) do t[k] = v end
  return assert(s.create_entity(t), n .. " " .. mx .. "," .. my)
end
local function v(n) return {type = "virtual", name = "signal-" .. n} end
local function wire(a, ai, b, bi) assert(a.get_wire_connector(ai, true).connect_to(b.get_wire_connector(bi, true), false)) end
local px = x - west
local spec = kind == "red" and {inputs = {{"copper-plate", 0}, {"electronic-circuit", 9}, {"plastic-bar", 10}}, outs = {{2, 60}}, w = 45 * 2 + 3, h = 18}
  or {inputs = {{"copper-plate", 0}, {"electronic-circuit", 9}, {"iron-plate", 18}, {"steel-plate", 20}, {"sulfur", 27}, {"advanced-circuit", 35}}, outs = {{1, 20}, {34, 20}}, w = 28 * 2 + 7, h = 36}
for _, p in ipairs(spec.inputs) do
  local by = y + p[2] + 0.5
  for k = 1, 3 do mk("fast-transport-belt", px - k + 0.5, by, 4) end
  mk("fast-loader", px - 4, by, 4, {type = "output"})
  mk("infinity-chest", px - 5.5, by).set_infinity_container_filter(1, {name = p[1], count = 100, mode = "at-least"})
end
local rig = {x = x, y = y, west = west, kind = kind, w = spec.w, h = spec.h, outs = {}}
for _, o in ipairs(spec.outs) do
  local oy = y + o[1] + 0.5
  for k = 1, 18 do mk("fast-transport-belt", px - k + 0.5, oy, 12) end
  local gate = mk("fast-transport-belt", px - 19 + 0.5, oy, 12)
  local meter = mk("fast-transport-belt", px - 20 + 0.5, oy, 12)
  mk("fast-transport-belt", px - 21 + 0.5, oy, 12)
  mk("express-loader", px - 22, oy, 12, {type = "input"})
  mk("infinity-chest", px - 23.5, oy).remove_unfiltered_items = true
  local cy = oy < y + 10 and oy + 2.5 or oy - 3.5
  local clock = mk("decider-combinator", px - 19 + 0.5, cy, 8)
  clock.get_or_create_control_behavior().parameters = {conditions = {{first_signal = v("C"), comparator = "<", constant = 299}},
    outputs = {{signal = v("C"), copy_count_from_input = true}, {signal = v("C"), copy_count_from_input = false}}}
  wire(clock, defines.wire_connector_id.combinator_output_green, clock, defines.wire_connector_id.combinator_input_green)
  wire(clock, defines.wire_connector_id.combinator_output_red, gate, R)
  local gcb = gate.get_or_create_control_behavior()
  gcb.circuit_enable_disable = true
  gcb.circuit_condition = {first_signal = v("C"), comparator = "<", constant = 1000}
  local mcb = meter.get_or_create_control_behavior()
  mcb.read_contents = true mcb.read_contents_mode = defines.control_behavior.transport_belt.content_read_mode.pulse
  local tot = mk("arithmetic-combinator", px - 20 + 0.5, cy, 8)
  tot.get_or_create_control_behavior().parameters = {first_signal = v("each"), operation = "+", second_constant = 0, output_signal = v("each")}
  wire(tot, defines.wire_connector_id.combinator_output_green, tot, defines.wire_connector_id.combinator_input_green)
  wire(meter, R, tot, defines.wire_connector_id.combinator_input_red)
  mk("substation", px - 17, cy + (oy < y + 10 and 0.5 or -0.5))
  mk("electric-energy-interface", px - 14, cy + (oy < y + 10 and 0.5 or -0.5))
  rig.outs[#rig.outs + 1] = {gate = gate, tot = tot, full = o[2]}
end
mk("electric-energy-interface", px - 14, y + 5)
for _, p in pairs({{-12, 4}, {-7, 4}, {-2, 4}}) do mk("medium-electric-pole", px + p[1] + 0.5, y + p[2] + 0.5) end
mk("medium-electric-pole", x + 2.5, y + 5.5)
storage.rig = storage.rig or {}
storage.rig[name] = rig
rcon.print(name .. " fed")

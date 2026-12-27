-- the bench only: what is free, and the counters. ARGS: head:ITEM:X:K (K: of 60 ticks the head's last belt runs; 60 always),
-- pipe:FLUID:X:Y, drain:Y, ports:X:Y (six roboports), count:LABEL:X:Y
local s, F = game.surfaces.nauvis, game.forces.player
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name .. " " .. t.position[1] .. "," .. t.position[2]) return e end
local R, G = defines.wire_connector_id.circuit_red, defines.wire_connector_id.circuit_green
local CI, CIG = defines.wire_connector_id.combinator_input_red, defines.wire_connector_id.combinator_input_green
local CO, COG = defines.wire_connector_id.combinator_output_red, defines.wire_connector_id.combinator_output_green
local function wire(a, ai, b, bi) assert(a.get_wire_connector(ai, true).connect_to(b.get_wire_connector(bi, true), false)) end
-- power for the bench's own things
ent{name = "electric-energy-interface", position = {100, 0}}
for y = -12, 8, 4 do ent{name = "medium-electric-pole", position = {103.5, y + .5}} ent{name = "medium-electric-pole", position = {108.5, y + .5}} end
-- the clock: signal T counts 0..59
local one = ent{name = "constant-combinator", position = {104.5, -10.5}}
local sec = one.get_or_create_control_behavior().add_section()
sec.set_slot(1, {value = {type = "virtual", name = "signal-T", quality = "normal"}, min = 1})
local clk = ent{name = "arithmetic-combinator", position = {106.5, -10}, direction = 4}
clk.get_or_create_control_behavior().parameters = {first_signal = {type = "virtual", name = "signal-T"}, second_constant = 60, operation = "%", output_signal = {type = "virtual", name = "signal-T"}}
wire(one, R, clk, CI)
wire(clk, COG, clk, CIG)
storage.core = {count = {}}
for x = 96, 180, 5 do ent{name = "medium-electric-pole", position = {x + .5, 315.5}} end
local n = 0
for _, w in ipairs(ARGS.words) do
  local f = {} for p in w:gmatch("[^:]+") do f[#f + 1] = p end
  if f[1] == "head" then
    local item, x, k = f[2], tonumber(f[3]), tonumber(f[4])
    local gate
    for y = -7, -5 do local b = ent{name = "fast-transport-belt", position = {x + .5, y + .5}, direction = 8} if y == -5 then gate = b end end
    ent{name = "fast-loader", position = {x + .5, -8}, direction = 8, type = "output"}
    local c = ent{name = "infinity-chest", position = {x + .5, -9.5}}
    c.set_infinity_container_filter(1, {name = item, count = 100, mode = "at-least"})
    if k < 60 then
      local cb = gate.get_or_create_control_behavior()
      cb.circuit_enable_disable = true
      cb.circuit_condition = {first_signal = {type = "virtual", name = "signal-T"}, comparator = "<", constant = k}
      wire(gate, G, clk, COG)
    end
  elseif f[1] == "pipe" then
    local e = ent{name = "infinity-pipe", position = {tonumber(f[3]) + .5, tonumber(f[4]) + .5}}
    e.set_infinity_pipe_filter{name = f[2], percentage = 1, mode = "at-least"}
  elseif f[1] == "drain" then
    local y = tonumber(f[2]) + .5
    for x = 175, 177 do ent{name = "express-transport-belt", position = {x + .5, y}, direction = 12} end
    ent{name = "express-loader", position = {174, y}, direction = 12, type = "input"}
    ent{name = "infinity-chest", position = {172.5, y}}.remove_unfiltered_items = true
  elseif f[1] == "ports" then
    local x, y = tonumber(f[2]), tonumber(f[3])
    for k = 0, 5 do ent{name = "roboport", position = {x + 20 + 46 * k, y + 44}}.energy = 1e8 end
    for px = x - 4, x + 250, 7 do local p = s.find_entities_filtered{position = {px + .5, y + 40.5}} if #p == 0 then ent{name = "medium-electric-pole", position = {px + .5, y + 40.5}} end end
  elseif f[1] == "count" then
    local label, x, y = f[2], tonumber(f[3]), tonumber(f[4])
    local belt = s.find_entities_filtered{position = {x + .5, y + .5}, type = {"transport-belt", "underground-belt", "splitter"}}[1]
    -- the first plain belt downstream reads what passes
    for _ = 1, 30 do if not belt or belt.type == "transport-belt" then break end
      if belt.type == "underground-belt" and belt.belt_to_ground_type == "input" then belt = belt.underground_belt_neighbour else belt = belt.belt_neighbours.outputs[1] end end
    if belt and belt.type == "transport-belt" then
      local cb = belt.get_or_create_control_behavior()
      cb.circuit_enable_disable = false cb.read_contents = true
      cb.read_contents_mode = defines.control_behavior.transport_belt.content_read_mode.pulse
      n = n + 1
      local m = ent{name = "arithmetic-combinator", position = {(n % 40) * 2 + 96.5, 318 - 3 * math.floor(n / 40)}}
      m.get_or_create_control_behavior().parameters = {first_signal = {type = "virtual", name = "signal-each"}, second_constant = 0, operation = "+", output_signal = {type = "virtual", name = "signal-each"}}
      wire(belt, R, m, CI)
      wire(m, COG, m, CIG)
      storage.core.count[label] = m
    else rcon.print("no belt to count " .. label .. " " .. x .. "," .. y) end
  end
end
-- one grid: every pole network joined to the bench's, whatever the distance (power is free)
local poles = s.find_entities_filtered{type = "electric-pole"}
local main = s.find_entities_filtered{position = {103.5, -11.5}, type = "electric-pole"}[1]
local joined = 0
for _, p in ipairs(poles) do
  if p.electric_network_id ~= main.electric_network_id then
    p.get_wire_connector(defines.wire_connector_id.pole_copper, true).connect_to(main.get_wire_connector(defines.wire_connector_id.pole_copper, true), false)
    joined = joined + 1
  end
end
local dead = {}
for _, e in ipairs(s.find_entities_filtered{type = {"assembling-machine", "inserter"}}) do
  if not e.is_connected_to_electric_network() then dead[#dead + 1] = e.name .. "@" .. e.position.x .. "," .. e.position.y end end
rcon.print("fed; counters " .. n .. ", grids joined by the bench " .. joined .. ", without power " .. #dead .. " " .. (dead[1] or ""))

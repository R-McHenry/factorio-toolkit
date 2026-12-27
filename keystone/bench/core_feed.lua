-- the bench only: what is free, the study and the counters. ARGS:
--   north:ITEM:X:K  west:ITEM:Y:K (a lane head at the north or west edge; of 60 ticks its last belt runs K; 60 always)
--   pipe:FLUID:Y (west edge)  ports:X:Y (six roboports over the works)  study:TECH  count:LABEL:X:Y
local s, F = game.surfaces.nauvis, game.forces.player
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name .. " " .. t.position[1] .. "," .. t.position[2]) return e end
local R, G = defines.wire_connector_id.circuit_red, defines.wire_connector_id.circuit_green
local CI, CIG = defines.wire_connector_id.combinator_input_red, defines.wire_connector_id.combinator_input_green
local CO, COG = defines.wire_connector_id.combinator_output_red, defines.wire_connector_id.combinator_output_green
local function wire(a, ai, b, bi) assert(a.get_wire_connector(ai, true).connect_to(b.get_wire_connector(bi, true), false)) end
ent{name = "electric-energy-interface", position = {-16, 200}}
ent{name = "medium-electric-pole", position = {-12.5, 200.5}}
ent{name = "medium-electric-pole", position = {-15.5, 197.5}}    -- the clock
for py = 418, 448, 3 do for px = -22, -4, 6 do ent{name = "medium-electric-pole", position = {px + .5, py + .5}} end end    -- the counters
local one = ent{name = "constant-combinator", position = {-17.5, 194.5}}
one.get_or_create_control_behavior().add_section().set_slot(1, {value = {type = "virtual", name = "signal-T", quality = "normal"}, min = 1})
local clk = ent{name = "arithmetic-combinator", position = {-15.5, 195}}
clk.get_or_create_control_behavior().parameters = {first_signal = {type = "virtual", name = "signal-T"}, second_constant = 60, operation = "%", output_signal = {type = "virtual", name = "signal-T"}}
wire(one, R, clk, CI)
wire(clk, COG, clk, CIG)
storage.core = {count = {}}
local n = 0
local function source(item, x, y, dx, dy, dir, k)    -- (x, y): the layout's first cell; (dx, dy): the way out to the source
  local gate
  for i = 3, 1, -1 do local b = ent{name = "fast-transport-belt", position = {x + i * dx + .5, y + i * dy + .5}, direction = dir} if i == 1 then gate = b end end
  ent{name = "fast-loader", position = {x + 4.5 * dx + .5, y + 4.5 * dy + .5}, direction = dir, type = "output"}
  ent{name = "infinity-chest", position = {x + 6 * dx + .5, y + 6 * dy + .5}}.set_infinity_container_filter(1, {name = item, count = 100, mode = "at-least"})
  if k < 60 then
    local cb = gate.get_or_create_control_behavior()
    cb.circuit_enable_disable = true
    cb.circuit_condition = {first_signal = {type = "virtual", name = "signal-T"}, comparator = "<", constant = k}
    wire(gate, G, clk, COG)
  end
end
for _, w in ipairs(ARGS.words) do
  local f = {} for p in w:gmatch("[^:]+") do f[#f + 1] = p end
  if f[1] == "north" then source(f[2], tonumber(f[3]), 0, 0, -1, 8, tonumber(f[4]))
  elseif f[1] == "west" then source(f[2], 0, tonumber(f[3]), -1, 0, 4, tonumber(f[4]))
  elseif f[1] == "pipe" then
    ent{name = "infinity-pipe", position = {-.5, tonumber(f[3]) + .5}}.set_infinity_pipe_filter{name = f[2], percentage = 1, mode = "at-least"}
  elseif f[1] == "ports" then
    local x, y = tonumber(f[2]), tonumber(f[3])
    for k = 0, 5 do ent{name = "roboport", position = {x + 20 + 46 * k, y + 44}}.energy = 1e8 end
    for px = x - 4, x + 250, 7 do if #s.find_entities_filtered{position = {px + .5, y + 40.5}} == 0 then ent{name = "medium-electric-pole", position = {px + .5, y + 40.5}} end end
  elseif f[1] == "port" then    -- a further roboport, its north-west cell, with a pole east of it
    local x, y = tonumber(f[2]), tonumber(f[3])
    ent{name = "roboport", position = {x + 2, y + 2}}.energy = 1e8
    ent{name = "medium-electric-pole", position = {x + 5.5, y + 2.5}}
  elseif f[1] == "study" then
    local function pre(t) for _, p in pairs(t.prerequisites) do if not p.researched then pre(p) p.researched = true end end end
    local t = F.technologies[f[2]] pre(t)
    F.cancel_current_research() assert(F.add_research(t), "not queued")
    local packs = {} for _, i in pairs(t.research_unit_ingredients) do packs[#packs + 1] = i.name end
    rcon.print(string.format("study %s: %d units of %g s, %s; lab speed bonus %g, productivity %g, hand %d", t.name, t.research_unit_count, t.research_unit_energy / 60,
      table.concat(packs, " "), F.laboratory_speed_modifier, F.laboratory_productivity_bonus, F.inserter_stack_size_bonus))
  elseif f[1] == "count" then
    local label, x, y = f[2], tonumber(f[3]), tonumber(f[4])
    local belt = s.find_entities_filtered{position = {x + .5, y + .5}, type = {"transport-belt", "underground-belt", "splitter"}}[1]
    for _ = 1, 30 do if not belt or belt.type == "transport-belt" then break end
      if belt.type == "underground-belt" and belt.belt_to_ground_type == "input" then belt = belt.underground_belt_neighbour else belt = belt.belt_neighbours.outputs[1] end end
    if belt and belt.type == "transport-belt" then
      local cb = belt.get_or_create_control_behavior()
      cb.read_contents = true
      cb.read_contents_mode = defines.control_behavior.transport_belt.content_read_mode.pulse
      if not label:match("%.head") or cb.circuit_enable_disable ~= true then cb.circuit_enable_disable = false end
      n = n + 1
      local m = ent{name = "arithmetic-combinator", position = {(n % 9) * 2 - 21.5, 420 + 3 * math.floor(n / 9)}}
      m.get_or_create_control_behavior().parameters = {first_signal = {type = "virtual", name = "signal-each"}, second_constant = 0, operation = "+", output_signal = {type = "virtual", name = "signal-each"}}
      wire(belt, R, m, CI)
      wire(m, COG, m, CIG)
      storage.core.count[label] = m
    else rcon.print("no belt to count " .. label .. " " .. x .. "," .. y) end
  end
end
local unpowered = 0
local poles = s.find_entities_filtered{type = "electric-pole"}
local main = s.find_entities_filtered{position = {-12.5, 200.5}, type = "electric-pole"}[1]
local nets, joined = {}, 0
for _, p in ipairs(poles) do nets[p.electric_network_id] = true end
local nn = 0 for _ in pairs(nets) do nn = nn + 1 end
for _, p in ipairs(poles) do
  if p.electric_network_id ~= main.electric_network_id then
    p.get_wire_connector(defines.wire_connector_id.pole_copper, true).connect_to(main.get_wire_connector(defines.wire_connector_id.pole_copper, true), false)
    joined = joined + 1
  end
end
local dead = {}
for _, e in ipairs(s.find_entities_filtered{type = {"assembling-machine", "inserter", "lab", "furnace"}}) do
  if not e.is_connected_to_electric_network() then dead[#dead + 1] = e.name .. "@" .. e.position.x .. "," .. e.position.y end end
for _, e in ipairs(s.find_entities_filtered{type = {"arithmetic-combinator"}}) do if not e.is_connected_to_electric_network() then unpowered = unpowered + 1 end end
assert(unpowered == 0, "unpowered combinators " .. unpowered)
rcon.print("fed; counters " .. n .. "; separate grids " .. nn .. " (joined by the bench, " .. joined .. " wires); without power " .. #dead .. " " .. (dead[1] or ""))

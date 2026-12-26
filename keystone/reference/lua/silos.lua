-- the bench only: every rocket that is ready goes up (empty, to nowhere); and what has been made and eaten since the start. ARGS: go | read
local s, F = game.surfaces.nauvis, game.forces.player local st = {} for k, v in pairs(defines.entity_status) do st[v] = k end
local o = {} for _, e in pairs(s.find_entities_filtered{name = "rocket-silo", force = F}) do
  if ARGS.words[1] == "go" and e.rocket_silo_status == defines.rocket_silo_status.rocket_ready then e.launch_rocket() end o[#o + 1] = st[e.status] .. " parts " .. e.rocket_parts end
local q, f = F.get_item_production_statistics(s), F.get_fluid_production_statistics(s) local r = {}
for _, n in ipairs{"rocket-part", "low-density-structure", "processing-unit", "rocket-fuel"} do r[#r + 1] = n .. " +" .. q.get_input_count(n) end
for _, n in ipairs{"copper-ore", "iron-ore", "calcite", "copper-plate", "iron-plate", "plastic-bar"} do r[#r + 1] = n .. " -" .. q.get_output_count(n) end
for _, n in ipairs{"light-oil", "sulfuric-acid"} do r[#r + 1] = n .. " -" .. math.floor(f.get_output_count(n)) end
rcon.print("tick " .. game.tick .. " launched " .. F.rockets_launched .. " | " .. table.concat(r, ", ") .. " | " .. table.concat(o, "; "))

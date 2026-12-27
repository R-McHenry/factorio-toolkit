-- TEST ONLY: the studies and the parts of the oil block, given (the home play does not make them yet)
local f = game.forces.player
for _, t in pairs{"fluid-handling", "oil-gathering", "oil-processing", "plastics", "advanced-circuit", "sulfur-processing"} do f.technologies[t].researched = true end
local s = game.surfaces.nauvis
local need = {["assembling-machine-1"] = 13, ["chemical-plant"] = 4, ["fast-inserter"] = 17, ["long-handed-inserter"] = 21, ["medium-electric-pole"] = 20, ["offshore-pump"] = 3, ["oil-refinery"] = 4, ["pipe"] = 48, ["pipe-to-ground"] = 40, ["pumpjack"] = 5, ["small-electric-pole"] = 3, ["splitter"] = 10, ["transport-belt"] = 334, ["underground-belt"] = 42}
for name, n in pairs(need) do
  for _, c in pairs(s.find_entities_filtered{name = "storage-chest", force = f}) do
    if n <= 0 then break end
    n = n - c.insert{name = name, count = n}
  end
  if n > 0 then rcon.print("no room for " .. name .. " " .. n) end
end

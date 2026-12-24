-- the bench only: modules put in for free. ARGS SURFACE MODULE COUNT RECIPE [RECIPE ...]: COUNT of MODULE into every machine on SURFACE with that recipe
local w = ARGS.words
if w[4] == "drills" then local k = 0 for _, e in pairs(game.surfaces[w[1]].find_entities_filtered{force = "player", name = w[5] or "big-mining-drill"}) do k = k + e.get_module_inventory().insert{name = w[2], count = tonumber(w[3])} end rcon.print(k .. " " .. w[2] .. " in the drills") return end
local s, n, want = game.surfaces[w[1]], 0, {} for i = 4, #w do want[w[i]] = true end
for _, e in pairs(s.find_entities_filtered{force = "player", type = "assembling-machine"}) do local r = e.get_recipe() if r and want[r.name] then n = n + e.get_module_inventory().insert{name = w[2], count = tonumber(w[3])} end end rcon.print(n .. " " .. w[2] .. " in")

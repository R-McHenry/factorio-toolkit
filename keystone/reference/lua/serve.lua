-- the bench only. lay SURFACE: every ghost of floor, then of buildings, made real, for free. serve SURFACE ...: what each requester chest asks for put into it for free, and counted (a stand-in for freight and robots)
local w = ARGS.words
if w[1] == "lay" then local s, t, n = game.surfaces[w[2]], 0, 0
  for k = 1, 3 do for _, e in pairs(s.find_entities_filtered{type = "tile-ghost"}) do if e.valid and e.revive() then t = t + 1 end end end
  for k = 1, 3 do for _, e in pairs(s.find_entities_filtered{type = "entity-ghost"}) do if e.valid then local a, r = e.silent_revive() if r then n = n + 1 end end end end
  rcon.print(t .. " floor, " .. n .. " buildings laid; left " .. s.count_entities_filtered{type = {"entity-ghost", "tile-ghost"}}) return end
storage.served = storage.served or {}
for i = 2, #w do local s = game.surfaces[w[i]] storage.served[w[i]] = storage.served[w[i]] or {} local c = storage.served[w[i]]
  for _, e in pairs(s.find_entities_filtered{name = "requester-chest"}) do for _, p in pairs(e.get_logistic_point()) do for _, f in pairs(p.filters or {}) do
    local miss = f.count - e.get_item_count(f.name) if miss > 0 then local k = e.insert{name = f.name, count = miss} c[f.name] = (c[f.name] or 0) + k end end end end
  rcon.print(w[i] .. " served so far: " .. serpent.line(c)) end

-- What the viewer holds now (SPEC V2, V4).
local s = game.surfaces["fkview"]
local n = 0
if s then for _ in pairs(s.find_entities()) do n = n + 1 end end
helpers.write_file("__OUT__", helpers.table_to_json({entities = n, tick = game.tick, paused = game.tick_paused}))

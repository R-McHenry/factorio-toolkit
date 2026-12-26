-- Ram's floor, all of it at once. ARGS surface=platform-N
local s, t = game.surfaces[ARGS.kv.surface], {} for _, r in ipairs{{-30, -34, 29, 32}} do for x = r[1], r[3] do for y = r[2], r[4] do if s.get_tile(x, y).name == "empty-space" then t[#t + 1] = {name = "space-platform-foundation", position = {x, y}} end end end end s.set_tiles(t) rcon.print(#t .. " floor")

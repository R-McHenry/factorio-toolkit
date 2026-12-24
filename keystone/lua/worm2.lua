-- the bench only: the second fight on a save with worms awake: what stands north of y -100 goes, then a block and a bait. ARGS X,Y COLS ROWS BAITX,Y rounds=N ppd=N wss=N
local s, f, kv, w = game.surfaces.vulcanus, game.forces.player, ARGS.kv, ARGS.words
for _, e in pairs(s.find_entities_filtered{area = {{-200, -300}, {100, -100}}, force = f}) do e.destroy() end
for i = 1, 6 do f.technologies["physical-projectile-damage-" .. i].researched = i <= tonumber(kv.ppd) f.technologies["weapon-shooting-speed-" .. i].researched = i <= tonumber(kv.wss) end
local function put(p, c, r, n) local x, y = p:match("(-?%d+),(-?%d+)") local k = 0 for i = 0, c - 1 do for j = 0, r - 1 do local q = {tonumber(x) + 2 * i + 1, tonumber(y) + 2 * j + 1} if s.can_place_entity{name = "gun-turret", position = q, force = f, build_check_type = defines.build_check_type.manual} then local e = s.create_entity{name = "gun-turret", position = q, force = f} e.insert{name = "firearm-magazine", count = n} k = k + 1 end end end return k end
rcon.print("block " .. put(w[1], tonumber(w[2]), tonumber(w[3]), tonumber(kv.rounds)) .. " bait " .. put(w[4], 4, 1, 10))

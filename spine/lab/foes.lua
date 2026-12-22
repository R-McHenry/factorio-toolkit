-- where the enemy is: ARGS X0,Y0,X1,Y1 (units on the move there, and nests), by blocks of 20
local w = ARGS.words local a, b, c, d = w[1]:match("^(-?%d+),(-?%d+),(-?%d+),(-?%d+)$")
local s = game.surfaces[ARGS.kv.on or "nauvis"] local box = {{tonumber(a), tonumber(b)}, {tonumber(c), tonumber(d)}}
local function count(f) local o = {} for _, e in pairs(s.find_entities_filtered(f)) do local k = e.name .. " " .. math.floor(e.position.x / 20) * 20 .. "," .. math.floor(e.position.y / 20) * 20 o[k] = (o[k] or 0) + 1 end return serpent.line(o) end
rcon.print(string.format("%.3f h", game.tick / 216000))
rcon.print("units " .. count{force = "enemy", type = "unit", area = box})
rcon.print("nests " .. count{force = "enemy", type = {"unit-spawner", "turret"}, area = box})

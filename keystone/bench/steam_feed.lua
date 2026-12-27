-- the bench only: a shore west of the pumps, an endless chest of coal onto the block's west-edge coal port, and a load
-- that is the only other thing on its grid. ARGS: X,Y (the block's origin) MW
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
if ARGS.words[2] == "shore" then
  local t = {} for i = x - 14, x - 6 do for j = y + 5, y + 12 do t[#t + 1] = {name = "water", position = {i, j}} end end s.set_tiles(t)
  rcon.print("shore") return
end
local py = y + 13
for k = 1, 3 do assert(s.create_entity{name = "fast-transport-belt", position = {x - k + 0.5, py + 0.5}, direction = 4, force = F}) end
assert(s.create_entity{name = "fast-loader", position = {x - 4, py + 0.5}, direction = 4, force = F, type = "output"})
local c = s.create_entity{name = "infinity-chest", position = {x - 5.5, py + 0.5}, force = F}
c.set_infinity_container_filter(1, {name = "coal", count = 100, mode = "at-least"})
local e = assert(s.create_entity{name = "electric-energy-interface", position = {x - 1, y + 2}, force = F})
local per = tonumber(ARGS.words[2]) * 1e6 / 60
e.power_production = 0 e.electric_buffer_size = per * 2 e.power_usage = per e.energy = 0
rcon.print("fed, load " .. ARGS.words[2] .. " MW")

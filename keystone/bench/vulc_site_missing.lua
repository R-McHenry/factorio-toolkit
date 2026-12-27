-- the bench only. ARGS: "key|name|x|y;..." -> the pieces that do not stand
local s = game.planets.vulcanus.surface
for k, n, x, y in ARGS.words[1]:gmatch("([^|;]+)|([^|;]+)|([^|;]+)|([^|;]+);") do
  if s.count_entities_filtered{name = n, position = {tonumber(x), tonumber(y)}, radius = 0.6} == 0 then rcon.print("MISS " .. k .. " " .. n .. " " .. x .. "," .. y) end
end

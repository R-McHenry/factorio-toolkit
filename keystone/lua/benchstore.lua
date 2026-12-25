-- the bench only: provider chests from X,Y [SURFACE] eastward, filled with what a far planet would have sent. ARGS X,Y ITEM=N ...
local x, y = ARGS.words[1]:match("^(-?%d+),(-?%d+)$") x, y = tonumber(x), tonumber(y) local s, made = game.surfaces[ARGS.words[2] or "nauvis"], 0
for k, n in pairs(ARGS.kv) do n = tonumber(n) while n > 0 do
  local c = s.find_entities_filtered{name = "passive-provider-chest", position = {x + .5, y + .5}}[1] or s.create_entity{name = "passive-provider-chest", position = {x + .5, y + .5}, force = "player"}
  local put = c and c.insert{name = k, count = n} or 0 n = n - put if n > 0 then x = x + 1 end if not c then rcon.print("no chest at " .. x .. "," .. y) return end end x = x + 1 end
rcon.print("chests to " .. x .. "," .. y)

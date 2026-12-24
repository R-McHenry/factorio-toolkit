-- eat.lua ITEM : which recipes use ITEM and how much of it each took so far (since built), with who is working now
local item, N, o = ARGS.words[1], {}, {}
for n, v in pairs(defines.entity_status) do N[v] = n end
for _, e in pairs(game.surfaces.nauvis.find_entities_filtered{type = {"assembling-machine", "rocket-silo"}, force = "player"}) do
  local r = e.get_recipe()
  if r then for _, i in pairs(r.ingredients) do if i.name == item then
    local k = r.name
    o[k] = o[k] or {n = 0, eaten = 0, on = 0, spot = math.floor(e.position.x) .. "," .. math.floor(e.position.y)}
    o[k].n, o[k].eaten = o[k].n + 1, o[k].eaten + i.amount * e.products_finished
    if e.status == defines.entity_status.working then o[k].on = o[k].on + 1 end
  end end end
end
local t = {}
for k, v in pairs(o) do t[#t + 1] = string.format("%8d %-28s %d machines, %d working, %s", v.eaten, k, v.n, v.on, v.spot) end
table.sort(t, function(a, b) return a > b end)
rcon.print(string.format("%.3f h", game.tick / 216000)) rcon.print(table.concat(t, "\n"))

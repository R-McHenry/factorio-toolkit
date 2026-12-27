-- the bench only: levels of the tanks of an area, what the refineries and solid fuel plants do, and crude and fuel counted. ARGS: X,Y W H
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local area = {{x, y}, {x + tonumber(ARGS.words[2]), y + tonumber(ARGS.words[3])}}
local level = {}
for _, t in pairs(s.find_entities_filtered{area = area, name = "storage-tank"}) do
  for n, v in pairs(t.get_fluid_contents()) do level[n] = math.floor(100 * v / 25000) end end
local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
local st, made = {}, {}
for _, e in pairs(s.find_entities_filtered{area = area, type = "assembling-machine"}) do
  local r = e.get_recipe().name
  if r:find("solid") or r == "advanced-oil-processing" or r == "rocket-fuel" then
    local k = r:gsub("solid%-fuel%-from%-", "sf-") st[k .. ":" .. (sn[e.status] or "?")] = (st[k .. ":" .. (sn[e.status] or "?")] or 0) + 1
    made[k] = (made[k] or 0) + e.products_finished end
end
local o = {"tick=" .. game.tick}
for _, n in pairs({"petroleum-gas", "light-oil", "heavy-oil"}) do o[#o + 1] = n .. "=" .. (level[n] or 0) end
for k, v in pairs(made) do o[#o + 1] = "made." .. k .. "=" .. v end
for k, v in pairs(st) do o[#o + 1] = "st." .. k .. "=" .. v end
rcon.print(table.concat(o, " "))

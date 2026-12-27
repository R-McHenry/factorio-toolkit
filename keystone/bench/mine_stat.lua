-- the bench only: one line for a mine and the smelter it feeds. ARGS: NAME X,Y (the smelter's origin)
local s = game.surfaces.nauvis
local x, y = ARGS.words[2]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local area = {{x - 70, y - 2}, {x + 58, y + 43}}
local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
local made, fst, ds, left = 0, {}, {}, {["iron-ore"] = 0, coal = 0}
for _, e in pairs(s.find_entities_filtered{area = area, type = "furnace"}) do
  local r = e.get_recipe() or e.previous_recipe and e.previous_recipe.name
  local k = type(r) == "string" and r or r and (type(r.name) == "string" and r.name or r.name.name) or "none"
  if k == "steel-plate" or (ARGS.words[1]:sub(1, 1) == "P" and k == "iron-plate") then made = made + e.products_finished end
  local t = sn[e.status] or "?" fst[t] = (fst[t] or 0) + 1
end
for _, e in pairs(s.find_entities_filtered{area = area, type = "mining-drill"}) do
  local t = (e.position.x > x - 18 and "coal." or "ore.") .. (sn[e.status] or "?") ds[t] = (ds[t] or 0) + 1
end
for _, e in pairs(s.find_entities_filtered{area = area, type = "resource"}) do left[e.name] = (left[e.name] or 0) + e.amount end
local out = {ARGS.words[1], "tick " .. game.tick, "made=" .. made, "ore-left=" .. left["iron-ore"], "coal-left=" .. left.coal}
for k, v in pairs(ds) do out[#out + 1] = k .. ":" .. v end
for k, v in pairs(fst) do out[#out + 1] = "f." .. k .. ":" .. v end
local onbelt = 0
for _, e in pairs(s.find_entities_filtered{area = area, type = {"transport-belt", "underground-belt", "splitter"}}) do
  onbelt = onbelt + e.get_item_count("iron-ore")
end
out[#out + 1] = "belt-ore=" .. onbelt
-- the ore belt just before it reaches the smelter: items on each lane of the west-edge port cell
local b = s.find_entities_filtered{area = {{x - 1, y + 4}, {x, y + 5}}, type = "transport-belt"}[1]
if b then out[#out + 1] = "lanes=" .. b.get_transport_line(1).get_item_count() .. "/" .. b.get_transport_line(2).get_item_count() end
rcon.print(table.concat(out, " "))

-- one reading as a line of json (beside whole_stat.lua): what the furnaces of the second and first iron districts have made,
-- the second's drills and furnaces by status, items on each lane of some stretches of belt, ghosts left. ARGS: none
local s = game.surfaces.nauvis
local name = {} for k, v in pairs(defines.entity_status) do name[v] = k end
local out = {tick = game.tick}
local function made(area)
  local t = {iron = 0, steel = 0}
  for _, e in pairs(s.find_entities_filtered{type = "furnace", area = area}) do
    local r = e.get_recipe() or (e.previous_recipe and e.previous_recipe.name)
    local n = type(r) == "userdata" and r.name or (type(r) == "table" and r.name) or r
    if type(n) ~= "string" then n = n and n.name end
    local k = n == "steel-plate" and "steel" or "iron"
    t[k] = t[k] + e.products_finished
  end
  return t
end
local function tally(type_, area)
  local t = {}
  for _, e in pairs(s.find_entities_filtered{type = type_, area = area}) do local k = name[e.status] or "?" t[k] = (t[k] or 0) + 1 end
  return t
end
local mine, smelt, first = {{455, -231}, {509, -184}}, {{519, -232}, {578, -194}}, {{455, -96}, {513, -43}}
out.second = made(smelt)
out.first = made(first)
out.drills = tally("mining-drill", mine)
out.steelrow = tally("furnace", {{519, -232}, {578, -210}})
out.platerow = tally("furnace", {{519, -210}, {578, -194}})
local function lanes(area, dir)
  local l, r = 0, 0
  for _, e in pairs(s.find_entities_filtered{area = area, type = "transport-belt"}) do
    if e.direction == dir then l = l + e.get_transport_line(1).get_item_count() r = r + e.get_transport_line(2).get_item_count() end
  end
  return {l, r}
end
local W, S = defines.direction.west, defines.direction.south
out.lanes = {
  join = lanes({{94.1, -295.9}, {119.9, -295.1}}, W),
  steeltrunk = lanes({{420.1, -212.9}, {438.9, -212.1}}, W),
  steelhead = lanes({{90.1, -253.9}, {90.9, -240.1}}, S),
  fe72 = lanes({{72.1, -253.9}, {72.9, -240.1}}, S), fe73 = lanes({{73.1, -253.9}, {73.9, -240.1}}, S),
  fe74 = lanes({{74.1, -253.9}, {74.9, -240.1}}, S), fe75 = lanes({{75.1, -253.9}, {75.9, -240.1}}, S)}
out.ghosts = s.count_entities_filtered{name = "entity-ghost"}
rcon.print(helpers.table_to_json(out))

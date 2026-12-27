-- the bench only, B's yard on Vulcanus. ARGS: make | stock X0,Y0,X1,Y1 (robots into the yard's ports, freight into its storage
-- chests, kept topped up by calling again) | read
local s, F = game.planets.vulcanus.surface, game.forces.player
local w = ARGS.words
local FREIGHT = {"calcite", "metallurgic-science-pack", "foundry", "big-mining-drill"}
local WANT = {5000, 2000, 30, 40}
if w[1] == "make" then
  F.technologies["space-platform-thruster"].researched = true
  F.unlock_space_location("vulcanus")
  local p = F.create_space_platform{name = "vyard", planet = "vulcanus", starter_pack = "space-platform-starter-pack"}
  p.apply_starter_pack()
  p.hub.destructible = false
  for _, e in pairs(p.surface.find_entities_filtered{}) do e.destructible = false end
  local sec = p.hub.get_requester_point().add_section()
  for i, n in ipairs(FREIGHT) do sec.set_slot(i, {value = {type = "item", name = n, quality = "normal", comparator = "="}, min = WANT[i], max = WANT[i], import_from = "vulcanus"}) end
  rcon.print("platform " .. p.name)
  return
end
if w[1] == "stock" then
  local x0, y0, x1, y1 = w[2]:match("(-?%d+),(-?%d+),(-?%d+),(-?%d+)")
  local area = {{tonumber(x0), tonumber(y0)}, {tonumber(x1), tonumber(y1)}}
  local robots, chests = 0, {}
  for _, e in pairs(s.find_entities_filtered{area = area, name = "roboport"}) do
    local inv = e.get_inventory(defines.inventory.roboport_robot)
    local have = inv.get_item_count("logistic-robot")
    if have < 50 and w[3] == "robots" then inv.insert{name = "logistic-robot", count = 50 - have} end
    robots = robots + 1
  end
  local list = s.find_entities_filtered{area = area, name = "storage-chest"}
  for i, e in ipairs(list) do
    local n = FREIGHT[(i - 1) % #FREIGHT + 1]
    local inv = e.get_inventory(defines.inventory.chest)
    inv.insert{name = n, count = 2000}
  end
  rcon.print("ports " .. robots .. " chests " .. #list)
  return
end
local o = {"tick=" .. game.tick}
o[#o + 1] = "launched=" .. F.rockets_launched
for _, p in pairs(F.platforms) do
  local inv = p.hub.get_inventory(defines.inventory.hub_main)
  for _, c in pairs(inv.get_contents()) do o[#o + 1] = "hub." .. c.name .. "=" .. c.count end
  inv.clear()
end
local st = F.get_item_production_statistics(s)
for _, n in ipairs{"rocket-part", "processing-unit", "low-density-structure", "rocket-fuel", "advanced-circuit", "electronic-circuit", "plastic-bar", "copper-plate", "iron-plate"} do
  o[#o + 1] = "made." .. n .. "=" .. st.get_input_count(n) end
local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
local t = {}
for _, e in pairs(s.find_entities_filtered{type = {"assembling-machine", "rocket-silo"}}) do
  local r = e.get_recipe() local k = (r and r.name or e.name) .. ":" .. (sn[e.status] or "?") t[k] = (t[k] or 0) + 1 end
for k, v in pairs(t) do o[#o + 1] = "st." .. k .. "=" .. v end
rcon.print(table.concat(o, " "))

-- the bench only: the platform that takes the rockets, and the goods it asks for.
-- ARGS: make ITEM | stock X,Y W H ITEM N (fill every storage chest of the area up to N of ITEM) | robots X,Y W H N | read ITEM
local s, F = game.surfaces.nauvis, game.forces.player
local what = ARGS.words[1]
local function area() local x, y = ARGS.words[2]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
  return {{x, y}, {x + tonumber(ARGS.words[3]), y + tonumber(ARGS.words[4])}} end
if what == "weight" then
  local o = {} for i = 2, #ARGS.words do local p = prototypes.item[ARGS.words[i]] o[#o + 1] = ARGS.words[i] .. " " .. p.weight .. " stack " .. p.stack_size end
  rcon.print(table.concat(o, "; ") )
elseif what == "make" then
  F.technologies["space-platform-thruster"].researched = true
  local p = F.create_space_platform{name = "yard", planet = "nauvis", starter_pack = "space-platform-starter-pack"}
  p.apply_starter_pack()
  local pt = p.hub.get_logistic_point()
  local rp = p.hub.get_requester_point()
  local sec = rp.add_section()
  sec.set_slot(1, {value = {type = "item", name = ARGS.words[2], quality = "normal", comparator = "="}, min = 1000000, max = 1000000, import_from = "nauvis"})
  rcon.print("platform " .. p.name .. " state " .. tostring(p.state))
elseif what == "stock" then
  local n = 0
  for _, e in pairs(s.find_entities_filtered{area = area(), name = "storage-chest"}) do
    local inv = e.get_inventory(defines.inventory.chest)
    local have = inv.get_item_count(ARGS.words[5])
    if have < tonumber(ARGS.words[6]) then inv.insert{name = ARGS.words[5], count = tonumber(ARGS.words[6]) - have} end
    n = n + 1
  end
  rcon.print("stocked " .. n)
elseif what == "robots" then
  local n = 0
  for _, e in pairs(s.find_entities_filtered{area = area(), name = "roboport"}) do
    e.get_inventory(defines.inventory.roboport_robot).insert{name = "logistic-robot", count = tonumber(ARGS.words[5])} n = n + 1 end
  rcon.print("robots into " .. n .. " ports")
elseif what == "read" then
  local o = {}
  for _, p in pairs(F.platforms) do
    local inv = p.hub.get_inventory(defines.inventory.hub_main)
    o[#o + 1] = "hub " .. inv.get_item_count(ARGS.words[2]) .. " state " .. p.state
    inv.clear()
  end
  rcon.print(table.concat(o, "; "))
end

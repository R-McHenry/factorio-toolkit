-- the clearing's spider, ARGS: give | go X Y | look. give (the test's gift, a ship lands it in the real run): one
-- spidertron with four rocket launchers and 400 rockets. go: walks there and shoots what comes within reach. look: where
-- it is, its health, rockets left, and the nests still standing of those asked for (spawners within 300 of base and farms).
local s, F = game.planets.gleba.surface, game.forces.player
local a = ARGS.words[1]
local function spider() return s.find_entities_filtered{type = "spider-vehicle", force = F, name = "spidertron"}[1] end
if a == "give" then
  F.technologies["rocketry"].researched = true
  local sp = s.create_entity{name = "spidertron", position = {30, -30}, force = F}
  local ammo = sp.get_inventory(defines.inventory.spider_ammo)
  for i = 1, #ammo do ammo[i].set_stack{name = "rocket", count = 100} end
  sp.get_inventory(defines.inventory.spider_trunk).insert{name = "rocket", count = 100}
  rcon.print("spider with " .. #ammo .. " launchers")
elseif a == "go" then
  spider().autopilot_destination = {tonumber(ARGS.words[2]), tonumber(ARGS.words[3])} rcon.print("walking")
else
  local sp = spider()
  if not sp then rcon.print("spider LOST") return end
  local rockets = sp.get_item_count("rocket")
  local nests = {}
  for _, n in pairs(s.find_entities_filtered{type = "unit-spawner"}) do
    local d = 1e9 for _, at in pairs{{46, 10}, {-19, 221}, {23, -210}, {-10, 100}, {15, -110}} do d = math.min(d, math.sqrt((n.position.x - at[1]) ^ 2 + (n.position.y - at[2]) ^ 2)) end
    if d <= 300 then nests[#nests + 1] = math.floor(n.position.x) .. "," .. math.floor(n.position.y) end
  end
  rcon.print(string.format("%d %d %d %d %d %s", math.floor(sp.position.x), math.floor(sp.position.y), math.floor(sp.health), rockets, sp.autopilot_destination and 1 or 0, table.concat(nests, ";")))
end

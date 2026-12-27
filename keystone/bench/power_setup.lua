-- test means only, on a fresh kickoff game: the ground at the coal field generated, no enemies, and at the site three
-- roboports (each on a free power source of its own, joined by no wire to the plant) with construction robots and the
-- layout's parts in storage chests (ARGS: ITEM=N ..., and coal=N for the starting handful), which robots carry
-- into the pilot boilers: fk carry coal 5 in @366,-188 (and @363,-188, @359,-188) once they are built.
local s, F = game.surfaces.nauvis, game.forces.player
for cx = math.floor(96 / 32), math.floor(512 / 32) do
  for cy = math.floor(-320 / 32), math.floor(-64 / 32) do s.request_to_generate_chunks({cx * 32 + 16, cy * 32 + 16}, 0) end
end
s.force_generate_chunk_requests()
local n = 0
for _, e in pairs(s.find_entities_filtered{force = "enemy"}) do e.destroy() n = n + 1 end
game.map_settings.enemy_expansion.enabled = false
game.map_settings.pollution.enabled = false
s.clear_pollution()
local chests = {}
for i, x in ipairs({250, 300, 350}) do
  local port = assert(s.create_entity{name = "roboport", position = {x, -170}, force = F})
  assert(s.create_entity{name = "medium-electric-pole", position = {x + 2.5, -167.5}, force = F})
  assert(s.create_entity{name = "electric-energy-interface", position = {x + 4, -167}, force = F})
  port.get_inventory(defines.inventory.roboport_robot).insert{name = "construction-robot", count = 60}
  port.get_inventory(defines.inventory.roboport_robot).insert{name = "logistic-robot", count = 10}
  for k = 0, 3 do
    local c = assert(s.create_entity{name = "storage-chest", position = {x - 6.5 - k, -167.5}, force = F})
    chests[#chests + 1] = c
  end
end
local i = 1
local function put(name, count)
  while count > 0 do
    local c = chests[(i % #chests) + 1] i = i + 1
    local k = c.get_inventory(defines.inventory.chest).insert{name = name, count = math.min(count, 50)}
    if k > 0 then count = count - k end
    if i > 5000 then error("chests full at " .. name) end
  end
end
for name, count in pairs(ARGS.kv) do put(name, tonumber(count)) end
rcon.print("site ready, enemies removed " .. n)

-- what a decon planner filtered to rocks does: volcanic rocks ordered out, on ground no demolisher owns. ARGS:
-- radius=R (round the camp) or cover=1 (everything inside some standing roboport's building area)
local s = game.planets.vulcanus.surface local n = 0
local names = {"big-volcanic-rock", "huge-volcanic-rock", "big-volcanic-rock-hot", "huge-volcanic-rock-hot"}
local function order(filter) filter.name = names
  for _, e in pairs(s.find_entities_filtered(filter)) do
    if not s.get_territory_for_chunk({math.floor(e.position.x / 32), math.floor(e.position.y / 32)}) and not e.to_be_deconstructed() and e.order_deconstruction(game.forces.player) then n = n + 1 end end end
if ARGS.kv.cover then
  for _, r in pairs(s.find_entities_filtered{name = "roboport"}) do local p = r.position order{area = {{p.x - 54, p.y - 54}, {p.x + 54, p.y + 54}}} end
else order{position = {0, 20}, radius = tonumber(ARGS.kv.radius or 120)} end
rcon.print("rocks ordered out: " .. n)

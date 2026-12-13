-- The ground of the story: the planner's lab surface (no cliffs) with iron ore under the drill
-- field. The same ore is ground.txt, which build.py reads; ground.py holds the box.
local s = game.get_surface('lab')
local ox0, oy0, ox1, oy1 = -40, -36, 30, -10      -- the ore, in tiles (ground.txt)
s.request_to_generate_chunks({(ox0 + ox1) / 2, (oy0 + oy1) / 2}, 3)
s.force_generate_chunk_requests()
local n = 0
for x = ox0, ox1 do
  for y = oy0, oy1 do
    if s.create_entity{name = 'iron-ore', position = {x + 0.5, y + 0.5}, amount = 1000000} then n = n + 1 end
  end
end
rcon.print(n)

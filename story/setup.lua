-- The ground of the story, made from stated lists: two iron ore patches and three runs of
-- cliffs on the planner's lab surface. The plan runs this at its start; ground.py runs it in a
-- private game of its own and reads the ground back with the toolkit (`ground.txt`), which is
-- what make.py reads. Nothing here is read by the compile: the toolkit hands the ground over.
local s = game.get_surface('lab')
-- the whole floor generated (ground.py reads the box -70,-60 .. 130,50)
for cx = -3, 4 do
  for cy = -2, 1 do s.request_to_generate_chunks({cx * 32 + 16, cy * 32 + 16}, 0) end
end
s.force_generate_chunk_requests()

-- Ore patches: a rounded box (a superellipse) about a centre, richer in the middle.
-- {centre x, centre y, half width, half height}
local PATCHES = {
  {-5, -18, 46, 11},     -- the first field's, north of the first smelter
  {-5, 40, 36, 6},       -- the second field's, south of the second smelter
}
local n = 0
for _, p in ipairs(PATCHES) do
  local px, py, a, b = p[1], p[2], p[3], p[4]
  for x = math.floor(px - a), math.ceil(px + a) do
    for y = math.floor(py - b), math.ceil(py + b) do
      local r = ((x + 0.5 - px) / a) ^ 4 + ((y + 0.5 - py) / b) ^ 4
      if r <= 1 then
        local amount = math.floor(300000 + 700000 * (1 - r))
        if s.create_entity{name = 'iron-ore', position = {x + 0.5, y + 0.5}, amount = amount} then
          n = n + 1
        end
      end
    end
  end
end

-- Cliffs: runs of cliffs, each {orientation, first x, last x, y}, one cliff every 4 tiles
-- (the game puts a cliff on its own 4-tile grid).
local CLIFFS = {
  {'west-to-east', 10, 62, 14},     -- between the first smelter and the second line
  {'west-to-east', -18, -6, 30},    -- west of the second smelter, across the second field's way north
  {'north-to-south', -58, -58, -14},  -- west of the mall (a run of one, then more below)
  {'north-to-south', -58, -58, -10},
  {'north-to-south', -58, -58, -6},
}
local c = 0
for _, run in ipairs(CLIFFS) do
  local o, x0, x1, y = run[1], run[2], run[3], run[4]
  for x = x0, x1, 4 do
    if s.create_entity{name = 'cliff', position = {x, y}, cliff_orientation = o} then c = c + 1 end
  end
end
rcon.print(n .. ' ore cells, ' .. c .. ' cliffs')

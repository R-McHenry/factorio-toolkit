-- reading only: smoke at the two nearest nests, how far from the kit any smoke lies (tiles, the larger of x and y), evolution
local s = game.surfaces.nauvis
local far = 0
for c in s.get_chunks() do
  local x, y = c.x * 32 + 16, c.y * 32 + 16
  if s.get_pollution({x, y}) > 0 then
    far = math.max(far, math.max(math.abs(x - 8), math.abs(y - 8)))
  end
end
local function at(p) return math.floor(s.get_pollution(p) * 10) / 10 end
rcon.print('smoke nest-north ' .. at({83, -249}) .. ' nest-west ' .. at({-239, -150}) .. ' farthest ' .. far .. ' evolution ' .. game.forces.enemy.get_evolution_factor(s))

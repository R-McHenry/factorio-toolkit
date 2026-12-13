-- After a picture: nothing of the layout stays in the viewer (SPEC V2). Entities go and the
-- picture's ground goes back to lab tiles.
local s = game.surfaces["fkview"]
if s then
  for _, e in pairs(s.find_entities()) do e.destroy() end
  local a = __AREA__
  local tiles = {}
  for x = a[1], a[3] do for y = a[2], a[4] do tiles[#tiles + 1] = {name = ((x + y) % 2 == 0) and "lab-dark-1" or "lab-dark-2", position = {x, y}} end end
  s.set_tiles(tiles, true, false, false, false)
end

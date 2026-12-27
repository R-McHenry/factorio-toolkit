-- TEST ONLY: the parts given. What stands in the way (the belts under the taps, trees, rocks) is taken away, and every
-- ghost of the second half is built by script. Word: clear | build
local s = game.surfaces.nauvis
if ARGS.words[1] == "clear" then
  for _, p in pairs{{22, 4}, {23, 4}, {10, -45}, {10, -44}, {48, 36}, {49, 36}, {17, 51}, {22, -12}} do
    for _, e in pairs(s.find_entities_filtered{position = {p[1] + 0.5, p[2] + 0.5}, type = "transport-belt"}) do e.destroy() end
  end
  local n = 0
  for _, e in pairs(s.find_entities_filtered{area = {{-20, -52}, {130, 100}}, type = {"tree", "simple-entity"}}) do
    local x, y = e.position.x, e.position.y
    if x > 55 then e.destroy() n = n + 1 end
  end
  rcon.print("cleared " .. n)
else
  local n, left = 0, 0
  for _, g in pairs(s.find_entities_filtered{name = "entity-ghost", area = {{-60, -60}, {150, 110}}}) do
    local _, e = g.revive{raise_revive = true}
    if e then n = n + 1 else left = left + 1 end
  end
  rcon.print("built " .. n .. " left " .. left)
end

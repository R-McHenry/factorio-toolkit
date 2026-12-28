-- the bench only, the one-time gifts a first start needs: 1 egg into each keeper (from a nest in the real run) and 2000
-- spoilage into each main store and keeper's chest (picked from wild plants). ARGS: X,Y of each segment
local s = game.planets.gleba.surface
for _, w in ipairs(ARGS.words) do
  local X, Y = w:match("(-?%d+),(-?%d+)") X, Y = tonumber(X), tonumber(Y)
  local k = s.find_entities_filtered{name = "biochamber", position = {X + 10.5, Y + 37.5}}[1]
  k.insert{name = "pentapod-egg", count = 1}
  for _, p in pairs{{6.5, 14.5}, {3.5, 37.5}} do s.find_entities_filtered{name = "steel-chest", position = {X + p[1], Y + p[2]}}[1].insert{name = "spoilage", count = 2000} end
  rcon.print("given to " .. w)
end

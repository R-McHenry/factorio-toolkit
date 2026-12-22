-- The floor of lantern, laid as foundation ghosts before its paste: ARGS surface=platform-N. Written by its make script.
-- The hub builds no floor that would close a ring round empty space, so the holes are filled; and a collector standing
-- while floor is still laid round it can jam for good, so the floor goes first.
local s, n = game.surfaces[ARGS.kv.surface], 0
for _, r in ipairs{{-10, -8, -3, -6}, {-1, -8, 0, 8}, {2, -8, 9, -6}, {-5, -5, -2, 7}, {1, -5, 4, 7}, {-7, -4, -6, -2}, {5, -4, 6, -2}, {-7, 1, -6, 3}, {5, 1, 6, 3}, {5, 4, 5, 7}, {-10, 5, -6, 7}, {6, 5, 10, 7}, {-3, 8, -2, 10}, {1, 8, 3, 10}, {-1, 9, -1, 10}} do
  for x = r[1], r[3] do
    for y = r[2], r[4] do
      if s.get_tile(x, y).name == "empty-space" then
        s.create_entity{name = "tile-ghost", inner_name = "space-platform-foundation", position = {x + 0.5, y + 0.5}, force = "player"}
        n = n + 1
      end
    end
  end
end
rcon.print(n .. " floor ghosts")

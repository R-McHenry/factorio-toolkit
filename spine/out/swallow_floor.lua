-- The floor of swallow, laid as foundation ghosts before its paste: ARGS surface=platform-N. Written by its make script.
-- The hub builds no floor that would close a ring round empty space, so the holes are filled; and a collector standing
-- while floor is still laid round it can jam for good, so the floor goes first.
local s, n = game.surfaces[ARGS.kv.surface], 0
for _, r in ipairs{{-11, -16, -9, 26}, {-8, -14, 7, 24}, {9, -14, 10, -13}, {10, -12, 10, 24}, {-12, -11, -12, -4}, {8, -11, 9, 22}, {-15, -9, -14, -8}, {12, -9, 13, -8}, {-13, -8, -13, -8}, {11, -8, 11, -5}, {-15, -6, -14, -5}, {12, -6, 13, -5}, {-13, -5, -13, -5}, {9, 23, 9, 24}, {-8, 25, 5, 25}, {-6, 26, -3, 26}, {2, 26, 5, 26}} do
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

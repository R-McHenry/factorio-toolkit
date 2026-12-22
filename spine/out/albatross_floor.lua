-- The floor of albatross, laid as foundation ghosts before its paste: ARGS surface=platform-N. Written by its make script.
-- The hub builds no floor that would close a ring round empty space, so the holes are filled; and a collector standing
-- while floor is still laid round it can jam for good, so the floor goes first.
local s, n = game.surfaces[ARGS.kv.surface], 0
for _, r in ipairs{{-11, -17, -9, 37}, {-3, -17, -1, 42}, {5, -17, 7, 41}, {-13, -14, -12, -13}, {-8, -14, -4, 42}, {0, -14, 4, 42}, {8, -14, 12, -13}, {-12, -12, -12, 37}, {8, -12, 11, 37}, {-14, -10, -13, -10}, {12, -8, 12, -6}, {-16, -7, -14, -5}, {13, -7, 15, -5}, {-13, -6, -13, -6}, {-15, 0, -14, 1}, {13, 0, 14, 1}, {-13, 1, -13, 1}, {12, 1, 12, 1}, {-16, 3, -13, 5}, {12, 3, 15, 5}, {-15, 6, -13, 13}, {12, 6, 14, 13}, {-16, 7, -16, 9}, {15, 7, 15, 9}, {-16, 11, -16, 13}, {15, 11, 15, 13}, {-13, 14, -13, 27}, {12, 14, 12, 27}, {-15, 15, -14, 16}, {13, 15, 14, 16}, {-16, 18, -14, 20}, {13, 18, 15, 20}, {-15, 21, -14, 28}, {13, 21, 14, 28}, {-16, 22, -16, 24}, {15, 22, 15, 24}, {-16, 26, -16, 28}, {15, 26, 15, 28}, {-15, 30, -13, 31}, {12, 30, 14, 31}, {-15, 38, -13, 39}, {-10, 38, -9, 41}, {8, 38, 9, 40}, {12, 38, 14, 39}, {5, 42, 5, 42}} do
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

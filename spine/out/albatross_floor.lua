-- The floor of albatross, laid as foundation ghosts before its paste: ARGS surface=platform-N. Written by its make script.
-- The hub builds no floor that would close a ring round empty space, so the holes are filled; and a collector standing
-- while floor is still laid round it can jam for good, so the floor goes first.
local s, n = game.surfaces[ARGS.kv.surface], 0
for _, r in ipairs{{-11, -17, -9, 49}, {-4, -17, -2, 54}, {5, -17, 7, 53}, {-13, -14, -12, -13}, {-8, -14, -5, 54}, {-1, -14, 4, 54}, {8, -14, 12, -13}, {-12, -12, -12, 49}, {8, -12, 11, 49}, {-16, -11, -14, -9}, {13, -11, 15, -9}, {-18, -10, -17, -10}, {-13, -10, -13, -10}, {12, -10, 12, -3}, {-16, -7, -14, -2}, {13, -7, 15, -2}, {-13, -6, -13, -3}, {-18, -4, -17, -2}, {16, -4, 17, -2}, {-15, 0, -14, 1}, {13, 0, 14, 1}, {-13, 1, -13, 1}, {12, 1, 12, 1}, {-16, 3, -13, 5}, {12, 3, 15, 5}, {-15, 6, -13, 13}, {12, 6, 14, 13}, {-16, 7, -16, 9}, {15, 7, 15, 9}, {-16, 11, -16, 13}, {15, 11, 15, 13}, {-13, 14, -13, 27}, {12, 14, 12, 27}, {-15, 15, -14, 16}, {13, 15, 14, 16}, {-16, 18, -14, 20}, {13, 18, 15, 20}, {-15, 21, -14, 28}, {13, 21, 14, 28}, {-16, 22, -16, 24}, {15, 22, 15, 24}, {-16, 26, -16, 28}, {15, 26, 15, 28}, {-15, 30, -13, 31}, {12, 30, 14, 31}, {-18, 37, -14, 39}, {13, 37, 17, 39}, {-13, 38, -13, 41}, {12, 38, 12, 41}, {-15, 40, -14, 41}, {13, 40, 14, 41}, {-15, 47, -14, 48}, {13, 47, 14, 48}, {-13, 48, -13, 48}, {12, 48, 12, 48}, {-13, 50, -13, 50}, {-10, 50, -9, 53}, {8, 50, 9, 52}, {12, 50, 12, 50}, {5, 54, 5, 54}} do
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

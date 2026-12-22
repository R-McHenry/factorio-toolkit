-- The floor of albatross, laid as foundation ghosts before its paste: ARGS surface=platform-N. Written by its make script.
-- The hub builds no floor that would close a ring round empty space, so the holes are filled; and a collector standing
-- while floor is still laid round it can jam for good, so the floor goes first.
local s, n = game.surfaces[ARGS.kv.surface], 0
for _, r in ipairs{{-11, -17, -9, 25}, {-3, -17, -1, 29}, {5, -17, 7, 29}, {-13, -14, -12, -13}, {-8, -14, -4, 30}, {0, -14, 4, 29}, {8, -14, 12, -13}, {-12, -12, -12, 25}, {8, -12, 11, 25}, {-14, -10, -13, -10}, {12, -8, 12, -6}, {-16, -7, -14, -5}, {13, -7, 15, -5}, {-13, -6, -13, -6}, {-15, 0, -14, 1}, {13, 0, 14, 1}, {-13, 1, -13, 1}, {12, 1, 12, 1}, {-16, 3, -13, 5}, {12, 3, 15, 5}, {-15, 6, -13, 12}, {12, 6, 14, 12}, {-16, 7, -16, 9}, {15, 7, 15, 9}, {-16, 11, -16, 13}, {15, 11, 15, 13}, {-15, 13, -14, 13}, {13, 13, 14, 13}, {-15, 15, -13, 16}, {12, 15, 14, 16}, {-13, 20, -13, 22}, {12, 20, 12, 22}, {-15, 21, -14, 22}, {13, 21, 14, 22}, {-11, 26, -11, 26}, {-9, 26, -9, 28}, {8, 26, 9, 28}, {11, 26, 11, 26}, {-3, 30, -3, 30}, {2, 30, 5, 30}} do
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

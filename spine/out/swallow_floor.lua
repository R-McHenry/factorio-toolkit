-- The floor of swallow, laid as foundation ghosts before its paste: ARGS surface=platform-N. Written by its make script.
-- The hub builds no floor that would close a ring round empty space, so the holes are filled; and a collector standing
-- while floor is still laid round it can jam for good, so the floor goes first.
local s, n = game.surfaces[ARGS.kv.surface], 0
for _, r in ipairs{{-9, -13, 7, -12}, {-8, -11, 7, 22}, {9, -11, 9, 22}, {-12, -10, -9, -8}, {8, -10, 8, 20}, {10, -10, 10, 22}, {-12, -7, -12, -4}, {-10, -7, -9, -1}, {-15, -6, -14, -5}, {12, -6, 13, -5}, {-13, -5, -13, -4}, {11, -5, 11, -4}, {-11, 4, -9, 24}, {-8, 23, 5, 23}, {-6, 24, -3, 24}, {2, 24, 5, 24}} do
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

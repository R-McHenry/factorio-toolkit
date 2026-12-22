-- Landfill under what gleba has on wetland, laid as tile ghosts before its paste. Written by its make script.
local s, n = game.surfaces.gleba, 0
for _, t in ipairs{{-59, -314}, {-74, -301}, {-81, -300}, {-55, -300}} do
  if s.get_tile(t[1], t[2]).name:find("wetland") and s.create_entity{name = "tile-ghost", inner_name = "landfill", position = {t[1] + 0.5, t[2] + 0.5}, force = "player"} then n = n + 1 end
end
rcon.print(n .. " landfill ghosts")

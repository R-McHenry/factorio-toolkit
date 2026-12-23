-- Landfill under what gleba_yumako has on wetland, laid as tile ghosts before its paste, and what grows there ordered out. Written by its make script.
local s, n = game.surfaces.gleba, 0
for _, t in ipairs{{-177, -432}, {-176, -432}, {-175, -432}, {-174, -432}, {-173, -432}, {-172, -432}, {-169, -431}, {-168, -431}, {-81, -300}, {-96, -297}, {-95, -297}, {-94, -297}, {-93, -297}, {-92, -297}, {-91, -297}, {-90, -297}, {-89, -297}, {-88, -297}, {-87, -297}, {-86, -297}} do
  for _, e in pairs(s.find_entities_filtered{type = {"tree", "plant", "simple-entity"}, area = {{t[1] - 0.2, t[2] - 0.2}, {t[1] + 1.2, t[2] + 1.2}}}) do      -- no landfill goes down where something grows
    if not e.to_be_deconstructed() then e.order_deconstruction(game.forces.player) end
  end
  if s.get_tile(t[1], t[2]).name:find("wetland") and s.create_entity{name = "tile-ghost", inner_name = "landfill", position = {t[1] + 0.5, t[2] + 0.5}, force = "player"} then n = n + 1 end
end
rcon.print(n .. " landfill ghosts")

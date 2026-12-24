-- Landfill under what gleba_jelly has on wetland, as tile ghosts, before its paste. First with the word `clear`, minutes before: what grows there is ordered
-- out, for a ghost laid under a tree is not looked at again when the tree is gone. Written by its make script.
local s, n = game.surfaces.gleba, 0
local clear = ARGS and ARGS.words[1] == "clear"
for _, t in ipairs{{-55, -300}, {-55, -299}, {-55, -298}, {-55, -297}, {-55, -296}, {-55, -295}, {-55, -294}, {-55, -293}, {-55, -292}, {-55, -291}, {-51, -289}, {-50, -289}, {-46, -279}, {-46, -278}, {-46, -277}, {-46, -276}, {-46, -275}, {-46, -274}, {-46, -273}, {-46, -272}, {-46, -271}, {-46, -270}, {-46, -269}, {-26, -254}, {-26, -253}, {-26, -252}, {-26, -251}, {-26, -250}, {-26, -249}, {-26, -248}, {-20, -240}, {-19, -240}, {-14, -240}, {-13, -240}, {-13, -239}, {-12, -239}} do
  if clear then
    for _, e in pairs(s.find_entities_filtered{type = {"tree", "plant", "simple-entity"}, area = {{t[1] - 0.2, t[2] - 0.2}, {t[1] + 1.2, t[2] + 1.2}}}) do
      if not e.to_be_deconstructed() and e.order_deconstruction(game.forces.player) then n = n + 1 end
    end
  elseif s.get_tile(t[1], t[2]).name:find("wetland") and s.create_entity{name = "tile-ghost", inner_name = "landfill", position = {t[1] + 0.5, t[2] + 0.5}, force = "player"} then n = n + 1 end
end
rcon.print(n .. (clear and " plants ordered out" or " landfill ghosts"))

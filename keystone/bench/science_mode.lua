-- the bench only: what one input's chest gives. ARGS: X,Y ITEM full|N  (N: a finite chest given N more items now)
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local row = {["copper-plate"] = 0, ["electronic-circuit"] = 9, ["iron-plate"] = 18, ["steel-plate"] = 20, sulfur = 27, ["advanced-circuit"] = 35}
local item, mode = ARGS.words[2], ARGS.words[3]
local at = {x - 5.5, y + row[item] + 0.5}
local c = s.find_entities_filtered{position = at, type = {"infinity-container", "container"}}[1]
local want = mode == "full" and "infinity-chest" or "steel-chest"
if c.name ~= want then
  c.destroy() c = s.create_entity{name = want, position = at, force = F}
  if mode == "full" then c.set_infinity_container_filter(1, {name = item, count = 100, mode = "at-least"}) end
end
if mode ~= "full" and tonumber(mode) > 0 then c.insert{name = item, count = tonumber(mode)} end

-- Two cells of Aquilo's fluorine line, by the well at -49,63, that the drawing took for land and that are sea: ice platform under them, then concrete, as the floor tool lays them. Nothing where the platform lies. ARGS X,Y ...
local s, n = game.surfaces.aquilo, 0
local floor = "refined-concrete" for _, w in pairs(game.forces.player.logistic_networks.aquilo or {}) do if w.get_item_count("concrete") > 9 then floor = "concrete" end end      -- a pipe wants more than ice under it; whichever floor there is
for _, w in ipairs(ARGS.words) do local x, y = w:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
  local at = s.get_tile(x, y) local want = at.collides_with("water_tile") and "ice-platform" or not at.name:find("concrete") and floor
  if want and s.count_entities_filtered{name = "tile-ghost", position = {x + .5, y + .5}, radius = .4} == 0 and s.create_entity{name = "tile-ghost", inner_name = want, position = {x + .5, y + .5}, force = "player"} then n = n + 1 end end
rcon.print(n .. " floor ghosts")

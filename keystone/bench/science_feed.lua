-- the bench only: full belts from endless chests onto the west-edge inputs, drains that take all of the output, and power.
-- ARGS: X,Y
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
for _, t in ipairs({"automation-science-pack", "logistic-science-pack", "chemical-science-pack", "engine", "advanced-circuit", "electronics", "steel-processing", "automation-2", "logistics-2", "fluid-handling"}) do F.technologies[t].researched = true end -- recipes; no bonus research
for _, r in ipairs({"pipe", "engine-unit", "inserter", "transport-belt"}) do assert(F.recipes[r].enabled, r) end
local ent = function(t) t.force = F local e = s.create_entity(t) assert(e, t.name) return e end
local function port(item, dy)
  local py = y + dy
  local out = item == nil
  local b = out and "express-transport-belt" or "fast-transport-belt"
  for k = 1, 3 do ent{name = b, position = {x - k + 0.5, py + 0.5}, direction = out and 12 or 4} end
  ent{name = out and "express-loader" or "fast-loader", position = {x - 4, py + 0.5}, direction = out and 12 or 4, type = out and "input" or "output"}
  local c = ent{name = "infinity-chest", position = {x - 5.5, py + 0.5}}
  if out then c.remove_unfiltered_items = true else c.set_infinity_container_filter(1, {name = item, count = 100, mode = "at-least"}) end
end
port("copper-plate", 0) port("electronic-circuit", 9) port("iron-plate", 18) port("steel-plate", 20) port("sulfur", 27) port("advanced-circuit", 35)
port(nil, 1) port(nil, 34)
ent{name = "electric-energy-interface", position = {x - 14, y + 4}}
for _, p in pairs({{-12, 4}, {-7, 4}, {-2, 4}, {2, 5}}) do ent{name = "medium-electric-pole", position = {x + p[1] + 0.5, y + p[2] + 0.5}} end
rcon.print("fed")

-- the bench only: every west-edge input of the works laid at X,Y, power, and a robot network along its south side.
-- Full belts from endless chests; red circuits come instead from a plain chest the bench fills (works_take.lua), so that it can be
-- thinned or cut. ARGS: X,Y W
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local W = tonumber(ARGS.words[2])
for _, t in pairs({"advanced-circuit", "fast-inserter", "electric-mining-drill"}) do F.technologies[t].researched = true end
for _, r in pairs(F.recipes) do r.enabled = true end
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name) return e end
for _, p in ipairs({{"iron-plate", 0}, {"electronic-circuit", 6}, {"steel-plate", 9}, {"copper-plate", 12}, {"advanced-circuit", 15}, {"stone-brick", 18}, {"coal", 35}, {"sulfur", 37}}) do
  local py = y + p[2]
  for k = 1, 3 do ent{name = "fast-transport-belt", position = {x - k + 0.5, py + 0.5}, direction = 4} end
  ent{name = "fast-loader", position = {x - 4, py + 0.5}, direction = 4, type = "output"}
  local red = p[1] == "advanced-circuit"
  local c = ent{name = red and "steel-chest" or "infinity-chest", position = {x - 5.5, py + 0.5}}
  if red then c.insert{name = p[1], count = 2000} else c.set_infinity_container_filter(1, {name = p[1], count = 100, mode = "at-least"}) end
end
local w = ent{name = "infinity-pipe", position = {x - 0.5, y + 29.5}} w.set_infinity_pipe_filter{name = "water", percentage = 1}
ent{name = "electric-energy-interface", position = {x - 12, y + 40}}
for px = -9, W + 40, 7 do ent{name = "medium-electric-pole", position = {x + px + 0.5, y + 40.5}} end
for k = 0, 5 do local p = ent{name = "roboport", position = {x + 20 + 46 * k, y + 44}} p.energy = 1e8 end
rcon.print("fed, powered, six ports")

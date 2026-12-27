-- the bench only: every west-edge input of the second works laid at X,Y (free supplies from endless chests and pipes), power, and
-- a robot network along its south side. ARGS: X,Y
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
for _, r in pairs(F.recipes) do r.enabled = true end
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name) return e end
for _, p in ipairs({{"iron-plate", 0}, {"stone-brick", 9}, {"iron-ore", 12}, {"copper-plate", 15}, {"electronic-circuit", 21}, {"processing-unit", 24}, {"advanced-circuit", 27}, {"steel-plate", 30}}) do
  local py = y + p[2]
  for k = 1, 3 do ent{name = "fast-transport-belt", position = {x - k + 0.5, py + 0.5}, direction = 4} end
  ent{name = "fast-loader", position = {x - 4, py + 0.5}, direction = 4, type = "output"}
  local c = ent{name = "infinity-chest", position = {x - 5.5, py + 0.5}}
  c.set_infinity_container_filter(1, {name = p[1], count = 100, mode = "at-least"})
end
for _, f in ipairs({{"water", 33}, {"lubricant", 36}}) do
  local w = ent{name = "infinity-pipe", position = {x - 0.5, y + f[2] + 0.5}} w.set_infinity_pipe_filter{name = f[1], percentage = 1}
end
ent{name = "electric-energy-interface", position = {x - 12, y + 56}}
for px = -9, 207, 7 do ent{name = "medium-electric-pole", position = {x + px + 0.5, y + 55.5}} end
for k = 0, 5 do local p = ent{name = "roboport", position = {x + 10 + 40 * k, y + 59}} p.energy = 1e8 end
rcon.print("fed, powered, six ports")

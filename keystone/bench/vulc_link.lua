-- the bench only. ARGS: X,Y (a melt block): the belt from its stone port (row 10) round to its void block at row 16. Or "pole".
local s, F = game.planets.vulcanus.surface, game.forces.player
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name .. " " .. t.position[1] .. "," .. t.position[2]) return e end
local function belt(x, y, d) ent{name = "fast-transport-belt", position = {x + 0.5, y + 0.5}, direction = d} end
if ARGS.words[1] == "pole" then
  ent{name = "medium-electric-pole", position = {-3.5, -140.5}}
  rcon.print("pole") return
end
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
belt(x - 1, y + 10, 12) belt(x - 2, y + 10, 12)
for j = 10, 15 do belt(x - 3, y + j, 8) end
belt(x - 3, y + 16, 4) belt(x - 2, y + 16, 4) belt(x - 1, y + 16, 4)
rcon.print("linked")

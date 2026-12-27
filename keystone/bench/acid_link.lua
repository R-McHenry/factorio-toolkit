-- the bench only: the joins of the three blocks laid as acid 40,150  battery 40,175  lube 40,195  robots 40,215.
local s, F = game.surfaces.nauvis, game.forces.player
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name .. " " .. t.position[1] .. "," .. t.position[2]) return e end
local function at(x, y, name, d) return ent{name = name, position = {x + 0.5, y + 0.5}, direction = d} end
-- acid: down column 38
at(39, 160, "pipe") for y = 160, 175 do at(38, y, "pipe") end at(39, 175, "pipe")
-- lubricant: down column 32
for x = 33, 39 do at(x, 201, "pipe") at(x, 221, "pipe") end for y = 201, 221 do at(32, y, "pipe") end
-- batteries: west from the battery block, down column 30, east into the robots
for x = 31, 39 do at(x, 177, "fast-transport-belt", 12) end
for y = 177, 230 do at(30, y, "fast-transport-belt", 8) end
for x = 30, 39 do at(x, 231, "fast-transport-belt", 4) end
rcon.print("joined")

-- the bench only. ARGS: X Y of one segment row (its west segment's 0,0) and how many segments. Everything given free:
-- endless yumako and jellynut at the west ports, endless water, seeds and packs taken into chests (emptied by gleb_stat),
-- power (not to the keeper's grid), rounds in the turrets and their chests. A 4th word: only the rounds of the last
-- segment (one grown on).
local s, F = game.planets.gleba.surface, game.forces.player
local X, Y, n = tonumber(ARGS.words[1]), tonumber(ARGS.words[2]), tonumber(ARGS.words[3])
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name .. " " .. t.position[1] .. "," .. t.position[2]) return e end
local function feed(item, x, y)
  for k = (item == "jellynut" and 2 or 1), 2 do ent{name = "fast-transport-belt", position = {x - k + 0.5, y + 0.5}, direction = 4} end
  ent{name = "fast-loader", position = {x - 3, y + 0.5}, direction = 4, type = "output"}
  ent{name = "infinity-chest", position = {x - 4.5, y + 0.5}}.set_infinity_container_filter(1, {name = item, count = 100, mode = "exactly"})
end
local function drain(x, y)
  for k = 1, 2 do ent{name = "fast-transport-belt", position = {x - k + 0.5, y + 0.5}, direction = 12} end
  ent{name = "fast-loader", position = {x - 3, y + 0.5}, direction = 12, type = "input"}
  ent{name = "steel-chest", position = {x - 4.5, y + 0.5}}
end
if ARGS.words[4] then X = X + 38 * (n - 1) n = 1 else
feed("yumako", X, Y) feed("jellynut", X, Y + 2)
ent{name = "fast-underground-belt", position = {X - 0.5, Y + 2.5}, direction = 4, type = "input"}
drain(X, Y + 9) drain(X, Y + 18)
ent{name = "infinity-pipe", position = {X - 0.5, Y + 22.5}}.set_infinity_pipe_filter{name = "water", percentage = 1, mode = "at-least"}
end
if not ARGS.words[4] then
  ent{name = "electric-energy-interface", position = {X + 33, Y - 3}}
  ent{name = "substation", position = {X + 29, Y - 3}}
end
local rounds = 0
for _, e in pairs(s.find_entities_filtered{name = {"gun-turret", "requester-chest"}, area = {{X, Y}, {X + 38 * n, Y + 37}}}) do rounds = rounds + e.insert{name = "piercing-rounds-magazine", count = 100} end
rcon.print("fed " .. n .. " segments at " .. X .. "," .. Y .. ", rounds " .. rounds)

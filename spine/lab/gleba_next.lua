-- bench only: spoilage (ARGS spoilage) once fruit runs, eggs (ARGS eggs) once nutrients do
local s = game.surfaces.gleba
local function chest(x, y, k, n) s.find_entities_filtered{position = {x + 0.5, y + 0.5}, type = "logistic-container"}[1].insert{name = k, count = n} end
if ARGS.words[1] == "spoilage" then chest(-54, -285, "spoilage", 2000) else chest(-81, -292, "pentapod-egg", 12) end

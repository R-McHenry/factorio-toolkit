-- the bench only: a grid of rods, accumulators and a load on Fulgora's landing island. ARGS: rods accumulators load_MW name
local s = game.surfaces.fulgora
for _, e in pairs(s.find_entities_filtered{force = "player"}) do if e.valid then e.destroy() end end
local n, m, kind = tonumber(ARGS.words[1]), tonumber(ARGS.words[2]), ARGS.words[4] or "lightning-rod"
local function put(name, x, y) if s.can_place_entity{name = name, position = {x, y}, force = "player"} then return s.create_entity{name = name, position = {x, y}, force = "player"} end end
local r, a = 0, 0
for y = -28, 8, 12 do for x = -14, 24, 12 do if put("substation", x, y) then end end end
for y = -30, 10, 7 do for x = -18, 26, 7 do if r < n and put(kind, x + 3, y + 3) then r = r + 1 end end end
for y = -30, 10, 2 do for x = -18, 26, 2 do if a < m and put("accumulator", x, y) then a = a + 1 end end end
rcon.print("rods " .. r .. " accumulators " .. a)

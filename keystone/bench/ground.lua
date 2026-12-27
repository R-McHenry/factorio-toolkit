-- the bench only: bare grass under the module. ARGS: X,Y W H
local s = game.surfaces.nauvis
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local w, h = tonumber(ARGS.words[2]), tonumber(ARGS.words[3])
s.request_to_generate_chunks({x + w / 2, y + h / 2}, 4) s.force_generate_chunk_requests()
for _, e in pairs(s.find_entities_filtered{area = {{x - 16, y - 6}, {x + w + 6, y + h + 6}}, type = {"tree", "simple-entity", "resource", "cliff"}}) do e.destroy() end
local t = {} for i = x - 16, x + w + 6 do for j = y - 6, y + h + 6 do t[#t + 1] = {name = "grass-1", position = {i, j}} end end s.set_tiles(t)
rcon.print("ground ready")

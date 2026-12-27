-- generate the chunks over the box. ARGS: X0,Y0,X1,Y1
local s = game.surfaces.nauvis
local x0, y0, x1, y1 = ARGS.words[1]:match("(-?%d+),(-?%d+),(-?%d+),(-?%d+)")
x0, y0, x1, y1 = tonumber(x0), tonumber(y0), tonumber(x1), tonumber(y1)
for cx = math.floor(x0 / 32), math.floor(x1 / 32) do
  for cy = math.floor(y0 / 32), math.floor(y1 / 32) do s.request_to_generate_chunks({cx * 32 + 16, cy * 32 + 16}, 0) end
end
s.force_generate_chunk_requests()
rcon.print("generated")

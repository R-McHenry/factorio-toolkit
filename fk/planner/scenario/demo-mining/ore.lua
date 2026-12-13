-- an iron ore patch on the lab surface: 14 x 14 tiles of 100000 ore around the origin
local s = game.get_surface('lab')
s.request_to_generate_chunks({0, 0}, 1)
s.force_generate_chunk_requests()
local n = 0
for x = -3, 10 do
  for y = -3, 10 do
    if s.create_entity{name = 'iron-ore', position = {x + 0.5, y + 0.5}, amount = 100000} then n = n + 1 end
  end
end
rcon.print(n)

-- BENCH ONLY: the other planets' ground near the landing
for _,n in pairs{"vulcanus","fulgora","gleba"} do local s=game.surfaces[n] or game.planets[n].create_surface() s.request_to_generate_chunks({0,0},8) s.force_generate_chunk_requests() game.forces.player.chart(s,{{-256,-256},{256,256}}) rcon.print(n.." ok") end

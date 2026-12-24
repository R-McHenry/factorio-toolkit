-- BENCH ONLY: ground out to the eastern patches
local s=game.surfaces.nauvis s.request_to_generate_chunks({250,-60},7) s.request_to_generate_chunks({480,-90},5) s.force_generate_chunk_requests() game.forces.player.chart(s,{{130,-200},{620,80}}) for _,e in pairs(s.find_entities_filtered{force="enemy"}) do e.destroy() end rcon.print("ok")

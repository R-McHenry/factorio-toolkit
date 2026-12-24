-- BENCH ONLY: ground in the far east with its nests left
local s=game.surfaces.nauvis s.request_to_generate_chunks({460,-90},7) s.force_generate_chunk_requests() game.forces.player.chart(s,{{300,-300},{680,140}}) rcon.print("ok")

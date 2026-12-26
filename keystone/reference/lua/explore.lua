-- the bench only: SURFACE generated R chunks round 0,0 (for a survey)
local s = game.surfaces[ARGS.words[1]] s.request_to_generate_chunks({0, 0}, tonumber(ARGS.words[2])) s.force_generate_chunk_requests() rcon.print("generated")

local s=game.surfaces[1]; s.request_to_generate_chunks({0,0},20); s.force_generate_chunk_requests(); rcon.print("ok")

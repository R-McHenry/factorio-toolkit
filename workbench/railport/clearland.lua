local s=game.surfaces[1]; s.request_to_generate_chunks({300,300},8); s.force_generate_chunk_requests()
local t={}; for x=180,420 do for y=180,420 do t[#t+1]={name="grass-1",position={x,y}} end end; s.set_tiles(t)
for _,e in pairs(s.find_entities_filtered{area={{180,180},{421,421}}}) do if e.valid then e.destroy() end end
game.forces.player.chart(s,{{180,180},{420,420}}); rcon.print("ok")

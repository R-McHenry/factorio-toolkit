-- reading: where the biters away from their nests are (by 40-cell squares, more than two together), what the base has lost, the nests nearest X,Y. ARGS X,Y
local s=game.surfaces.nauvis local x,y=ARGS.words[1]:match("(-?%d+),(-?%d+)") x,y=tonumber(x),tonumber(y) local u={}
for _,e in pairs(s.find_entities_filtered{type="unit",force="enemy",area={{x-420,y-300},{x+420,y+300}}}) do if #s.find_entities_filtered{type="unit-spawner",position=e.position,radius=30,limit=1}==0 then local k=math.floor(e.position.x/40)*40 ..","..math.floor(e.position.y/40)*40 u[k]=(u[k] or 0)+1 end end
local t={} for k,v in pairs(u) do if v>2 then t[#t+1]=k.."="..v end end
local f=game.forces.player.get_kill_count_statistics(s) local lost=0 for _,v in pairs(f.output_counts) do lost=lost+v end
rcon.print(string.format("%.3f",game.tick/216000).." lost "..lost.." | "..table.concat(t," ")) 

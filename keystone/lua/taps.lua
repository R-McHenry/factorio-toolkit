-- reading: where a hand and a chest can stand beside a belt that carries ITEM, in reach of a standing pole and of a roboport. ARGS ITEM [N]
local s=game.surfaces.nauvis local item=ARGS.words[1] local o,seen={},{}
local D={{0,-1,"S"},{1,0,"W"},{0,1,"N"},{-1,0,"E"}}
for _,b in pairs(s.find_entities_filtered{type="transport-belt",force="player"}) do local n=0 for l=1,2 do n=n+b.get_transport_line(l).get_item_count(item) end
 if n>=3 then for _,d in pairs(D) do local p,q={x=b.position.x+d[1],y=b.position.y+d[2]},{x=b.position.x+2*d[1],y=b.position.y+2*d[2]}
  local function free(c) return s.count_entities_filtered{area={{c.x-.4,c.y-.4},{c.x+.4,c.y+.4}},force={"player"}}==0 and not s.get_tile(c.x,c.y).collides_with("player") end
  if free(p) and free(q) then local lit=false for _,e in pairs(s.find_entities_filtered{type="electric-pole",position=p,radius=6}) do local r=e.prototype.get_supply_area_distance() if math.abs(e.position.x-p.x)<=r and math.abs(e.position.y-p.y)<=r then lit=true end end
   if lit and s.find_logistic_network_by_position(q,"player") then local k=math.floor(p.x/12)..","..math.floor(p.y/12) if not seen[k] then seen[k]=true o[#o+1]=string.format("belt %d,%d hand %d,%d %s chest %d,%d (%d)",math.floor(b.position.x),math.floor(b.position.y),math.floor(p.x),math.floor(p.y),d[3]=="S" and "S" or d[3]=="W" and "W" or d[3]=="N" and "N" or "E",math.floor(q.x),math.floor(q.y),n) end end end end end end
rcon.print(table.concat(o,"\n",1,math.min(#o,tonumber(ARGS.words[2] or 12))))

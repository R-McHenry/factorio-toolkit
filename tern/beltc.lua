-- the belts in X0,Y0,X1,Y1 with what lies on each lane
local w=ARGS.words local x0,y0,x1,y1=w[1]:match('(-?%d+),(-?%d+),(-?%d+),(-?%d+)')
for _,e in pairs(game.surfaces[1].find_entities_filtered{type={'transport-belt','underground-belt','splitter'},area={{x0,y0},{x1+1,y1+1}}}) do local o={} for i=1,2 do local l=e.get_transport_line(i) local t={} for _,c in pairs(l.get_contents()) do t[#t+1]=c.name..c.count end o[i]=table.concat(t,'+') end rcon.print(math.floor(e.position.x)..','..math.floor(e.position.y)..' d'..e.direction..' L '..o[1]..' R '..o[2]) end

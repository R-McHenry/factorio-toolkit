-- belts of a box that carry an item: X0,Y0,X1,Y1 ITEM
local w=ARGS.words local x0,y0,x1,y1=w[1]:match('^(-?%d+),(-?%d+),(-?%d+),(-?%d+)$') local o={}
for _,e in pairs(game.surfaces[1].find_entities_filtered{type={'transport-belt','underground-belt','splitter'},area={{x0,y0},{x1,y1}}}) do local t='' for l=1,2 do local c=e.get_transport_line(l).get_item_count(w[2]) t=t..(c>0 and (l==1 and 'L' or 'R') or '') end if t~='' then o[#o+1]=math.floor(e.position.x)..','..math.floor(e.position.y)..(e.type=='underground-belt' and 'u' or '')..e.direction..t end end
rcon.print(table.concat(o,' '))

-- the drills of a list that would stand on no ore: ARGS.words "x,y" (centres' cells)
local s=game.surfaces.nauvis local o={} for _,w in ipairs(ARGS.words) do local x,y=w:match("(-?%d+),(-?%d+)") x=tonumber(x)+0.5 y=tonumber(y)+0.5
 if s.count_entities_filtered{type="resource",area={{x-2.5,y-2.5},{x+2.5,y+2.5}}}==0 then o[#o+1]=w end end rcon.print(#o>0 and table.concat(o," ") or "all on ore")

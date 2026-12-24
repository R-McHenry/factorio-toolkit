-- flowm.lua x,y ...: items of the belt cell by unique id, for a count of what passes
local s=game.surfaces[1] for _,w in ipairs(ARGS.words) do local x,y=w:match('([^,]+),([^,]+)') x,y=x+0,y+0
 local e=s.find_entities_filtered{area={{x+.1,y+.1},{x+.9,y+.9}},type={'transport-belt','underground-belt','splitter'}}[1]
 local o={} for i=1,2 do for _,q in pairs(e.get_transport_line(i).get_detailed_contents()) do o[#o+1]=q.unique_id..(q.stack.name:sub(1,2)) end end rcon.print(w..' '..table.concat(o,' ')) end

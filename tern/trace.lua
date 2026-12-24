-- follows a belt from a cell downstream: every 6th tile and every splitter, with what it holds
local s=game.surfaces.nauvis local x,y,n=tonumber(ARGS.words[1]),tonumber(ARGS.words[2]),tonumber(ARGS.words[3] or 200)
local function at(x,y) return s.find_entities_filtered{type={'transport-belt','splitter','underground-belt'},area={{x+0.1,y+0.1},{x+0.9,y+0.9}}}[1] end
local function con(e) local r='' for l=1,2 do local c={} for _,q in pairs(e.get_transport_line(l).get_contents()) do c[#c+1]=q.name..'='..q.count end r=r..'['..table.concat(c,' ')..']' end return r end
local e=at(x,y) local seen={} for i=1,n do if not e or seen[e.unit_number] then break end seen[e.unit_number]=true
 if i%6==1 or e.type=='splitter' then rcon.print(e.position.x..','..e.position.y..' '..e.name..' d'..e.direction..' '..con(e)..(e.type=='splitter' and ' pri='..e.splitter_output_priority or '')) end
 local nx if e.type=='underground-belt' and e.belt_to_ground_type=='input' then nx=e.underground_belt_neighbour or e.linked_belt_neighbour else local o=e.belt_neighbours.outputs nx=o[tonumber(ARGS.words[4] or 1)] or o[1] end e=nx end
rcon.print('end '..(e and (e.position.x..','..e.position.y) or 'none'))

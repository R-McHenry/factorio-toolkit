-- uptr.lua X Y N: the belt upstream of X,Y, N pieces back, each with what its lanes hold where that changes
local w=ARGS.words local s=game.surfaces.nauvis
local e=s.find_entities_filtered{type={'transport-belt','underground-belt','splitter'},position={tonumber(w[1])+.5,tonumber(w[2])+.5},radius=.6}[1]
local last='' local seen={}
local function cont(e) local t={} for i=1,2 do local l=e.get_transport_line(i) local c={} for _,v in pairs(l.get_contents()) do c[#c+1]=v.name..v.count end t[#t+1]=(i==1 and 'L ' or 'R ')..table.concat(c,'+') end return table.concat(t,' ') end
local function kinds(q) return (q:gsub('%d+','')) end
for i=1,tonumber(w[3]) do if not e or seen[e.unit_number] then break end seen[e.unit_number]=true
 local c=cont(e) local inn=e.belt_neighbours.inputs
 if e.type=='underground-belt' and e.belt_to_ground_type=='output' then local dx=({[0]=0,[4]=-1,[8]=0,[12]=1})[e.direction] local dy=({[0]=1,[4]=0,[8]=-1,[12]=0})[e.direction]
  for k=1,8 do local q=s.find_entities_filtered{name=e.name,position={e.position.x+dx*k,e.position.y+dy*k},radius=.3}[1] if q and q.belt_to_ground_type=='input' and q.direction==e.direction then inn={q} break end end end
 if kinds(c)~=kinds(last) or #inn>1 or e.type=='splitter' then rcon.print(i..' '..e.name..' '..math.floor(e.position.x)..','..math.floor(e.position.y)..' d'..e.direction..' '..c..' feeds:'..#inn) end last=c
 local best for _,q in pairs(inn) do if not best or (q.direction==e.direction) then best=q end end e=best end
if e then rcon.print('at '..math.floor(e.position.x)..','..math.floor(e.position.y)) end

-- belt.lua X0 Y0 X1 Y1: what each belt cell carries, lane by lane, as letters
local w=ARGS.words; local s=game.surfaces[1]; local x0,y0,x1,y1=w[1]+0,w[2]+0,w[3]+0,w[4]+0
local K={} local n=0 local L='abcdefghijklmnopqrstuvwxyz'
local function key(i) if not K[i] then n=n+1 K[i]=L:sub(n,n) end return K[i] end
local A={['0']='^',['4']='>',['8']='v',['12']='<'}
for y=y0,y1 do local r={} for x=x0,x1 do local c='  .' local e=s.find_entities_filtered{area={{x+.1,y+.1},{x+.9,y+.9}},type={'transport-belt','underground-belt','splitter'}}[1]
 if e then local a={'-','-'} for i=1,2 do local q=e.get_transport_line(i) if #q>0 then a[i]=key(q[1].name) end end c=(A[tostring(e.direction)] or '?')..a[1]..a[2]
 else local o=s.find_entities_filtered{area={{x+.1,y+.1},{x+.9,y+.9}},force='player'}[1] if o then c=' #'..o.name:sub(1,1) end end r[#r+1]=c end rcon.print(string.format('%4d',y)..table.concat(r,' ')) end
local o={} for k,v in pairs(K) do o[#o+1]=v..'='..k end table.sort(o) rcon.print(table.concat(o,' '))

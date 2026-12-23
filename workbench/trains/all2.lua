local RD,F=defines.rail_direction,"player"
TT={trains={},variants={}}
local function put(s,n,p,d) local e=s.create_entity{name=n,position=p,direction=d,force=F}; if not e then error("cannot place "..n.." at "..p[1]..","..p[2]) end; return e end
local function rail(s,x,y,d) return s.find_entity("straight-rail",{x,y}) or put(s,"straight-rail",{x,y},d) end
-- walk from a rail's end: turns is a list of -1 left, 0 straight, 1 right
local function walk(s,r,dir,turns)
  local e=r.get_rail_end(dir)
  for _,t in ipairs(turns) do local ok
    for _,x in pairs(e.get_rail_extensions("rail")) do
      if (x.goal.direction-e.location.direction)%16==t%16 and x.goal.rail_layer==e.location.rail_layer then
        if not s.find_entity(x.name,x.position) or true then put(s,x.name,{x.position.x,x.position.y},x.direction) end
        e.move_forward(defines.rail_connection_direction[t==0 and "straight" or t<0 and "left" or "right"]); ok=true; break end end
    if not ok then error("no extension") end end
  return e end
local function sig(s,loc,kind) put(s,kind,{loc.position.x,loc.position.y},loc.direction) end
local function both(s,r,dir,out,inn) local e=r.get_rail_end(dir); if out then sig(s,e.out_signal_location,out) end; if inn then sig(s,e.in_signal_location,inn) end end
local H="straight-rail"
local function east_end(r) local e=r.get_rail_end(RD.front); return e.location.direction==4 and RD.front or RD.back end
local function west_end(r) return east_end(r)==RD.front and RD.back or RD.front end
function BUILD(name,c,seed)
  local s=game.create_surface(name,{width=1100,height=200}); s.generate_with_lab_tiles=true
  s.request_to_generate_chunks({230,0},11); s.force_generate_chunk_requests()
  local n=#c.cols
  for i,col in ipairs(c.cols) do
    local north=col.side=="N"; local k=north and -1 or 1; local base=north and -13 or 15; local neck
    for j=0,14 do local r=rail(s,col.x,base+k*2*j,0); if j==0 then neck=r end; if j==1 then col.sr=r end end
    local d=north and RD.back or RD.front                     -- the end that faces the trunk
    local E,W=(north and -1 or 1),(north and 1 or -1)
    if i<n then walk(s,neck,d,{E,E,E,E}) end
    if i>1 then walk(s,neck,d,{W,W,W,W}) end
    both(s,col.sr,d,c.exit,"rail-signal")
    local st=put(s,"train-stop",{col.x+(north and 2 or -2),base+k*28},north and 0 or 8)
    st.backer_name=col.name; st.trains_limit=c.limit or 50
  end
  for x=c.cols[1].x+14,c.cols[n].x-14,2 do rail(s,x,1,4) end
  for i=1,n-1 do if c.cols[i+1].x-c.cols[i].x==48 then local r=rail(s,c.cols[i].x+24,1,4); both(s,r,east_end(r),c.inner,c.inner) end end
  if c.link then local X0=c.link_x
    local r=rail(s,X0-1,1,4); local e=walk(s,r,east_end(r),{1,0,-1}); local y=e.location.position.y
    for x=X0+15,X0+53,2 do rail(s,x,y,4) end
    local l=rail(s,X0+53,y,4); walk(s,l,east_end(l),{-1,0,1})
    local a,b=rail(s,X0+15,y,4),rail(s,X0+51,y,4)
    both(s,a,east_end(a),c.link,nil); both(s,b,east_end(b),"rail-chain-signal",nil)
    a,b=rail(s,X0+53,1,4),rail(s,X0+17,1,4)
    both(s,a,west_end(a),c.link,nil); both(s,b,west_end(b),"rail-chain-signal",nil)
  end
  local rnd=game.create_random_generator(99991*seed+7)
  for q,i in ipairs(c.trains) do local col=c.cols[i]; local k=col.side=="N" and 1 or -1; local top=col.side=="N" and -38 or 40
    local up=col.side=="N" and 0 or 8
    local l1=put(s,"locomotive",{col.x,top},up); put(s,"cargo-wagon",{col.x,top+7*k},up); local l2=put(s,"locomotive",{col.x,top+14*k},(up+8)%16)
    for _,l in pairs{l1,l2} do l.insert{name="nuclear-fuel",count=3} end
    local t=l1.train; if #t.carriages~=3 then error("train of "..#t.carriages) end
    local w=function() return {{type="time",ticks=rnd(c.w1 or 120,c.w2 or 900),compare_type="and"}} end
    t.schedule={current=col.name=="A" and 1 or 2,records={{station="A",wait_conditions=w()},{station="B",wait_conditions=w()}}}
    t.manual_mode=false
    TT.trains[#TT.trains+1]={t=t,v=name,n=0,last=0,state=-1}
  end
end

for _,s in pairs(game.surfaces) do if s.name:find("#") then game.delete_surface(s) end end
local function tree(n) local c={} for i=0,n-1 do c[#c+1]={x=1+48*i,side=i%2==0 and "N" or "S",name=i%2==0 and "A" or "B"} end return c end
local function two() local c={} for i=0,3 do c[#c+1]={x=1+48*i,side=i%2==0 and "N" or "S",name="A"} end for i=0,3 do c[#c+1]={x=271+48*i,side=i%2==0 and "N" or "S",name="B"} end return c end
local C,R="rail-chain-signal","rail-signal"
local five,seven,three={1,2,3,4,5},{1,2,3,4,5,6,7},{1,2,5}
local V={{"w-tree-chain-nolimit",function() return {cols=tree(6),inner=C,exit=C,trains=five,w1=60,w2=400} end},
 {"w-tree-chain-limit",function() return {cols=tree(6),inner=C,exit=C,limit=1,trains=five,w1=60,w2=400} end},
 {"w-tree-regular",function() return {cols=tree(6),inner=R,exit=R,limit=1,trains=five,w1=60,w2=400} end},
 {"w-hybrid-hold-7",function() return {cols=two(),inner=C,exit=C,limit=1,trains=seven,link=R,link_x=178,w1=60,w2=400} end},
 {"w-hybrid-hold-3",function() return {cols=two(),inner=C,exit=C,limit=1,trains=three,link=R,link_x=178,w1=60,w2=400} end},
 {"w-hybrid-through-7",function() return {cols=two(),inner=C,exit=C,limit=1,trains=seven,link=C,link_x=178,w1=60,w2=400} end}}
for _,v in ipairs(V) do for seed=1,6 do BUILD(v[1].."#"..seed,v[2](),seed) end end
rcon.print("built "..#TT.trains.." trains")

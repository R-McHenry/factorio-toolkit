-- a test rig for the Aquilo ship's guns: a bare hull 30 wide with collectors, rocket and gun turrets fed from endless chests,
-- thrusters on pipes at a given fill. No chain: it measures what the guns ask and what is lost.
-- ARGS name= rocket=N(bow) frocket=N(per side) gun=N fgun=N(per side) rm=big|bigmed fuel= from= to=
local kv,F=ARGS.kv,game.forces.player
local function n(k,d) return tonumber(kv[k] or d) end
local p=F.create_space_platform{name=kv.name,planet=kv.from or "nauvis",starter_pack="space-platform-starter-pack"} p.apply_starter_pack()
local s,W,L=p.surface,30,n("len",70)
local x0,y0=-15,-35
local t={} for x=x0,x0+W-1 do for y=y0,y0+L-1 do t[#t+1]={name="space-platform-foundation",position={x,y}} end end s.set_tiles(t)
local function make(name,x,y,d) local e=s.create_entity{name=name,position={x,y},direction=d or 0,force=F} if not e then rcon.print("refused "..name.." "..x..","..y) end return e end
for _,cx in ipairs{4,11,18,25} do make("asteroid-collector",x0+cx+0.5,y0+0.5,0) end
local function aim(e,sizes) local i=1 for _,z in ipairs(sizes) do for _,k in ipairs{"metallic","carbonic","oxide"} do e.set_priority_target(i,z.."-"..k.."-asteroid") i=i+1 end end e.ignore_unprioritised_targets=true end
local function armed(name,x,y,half,dx,dy,item,sizes) local e=make(name,x,y) if not e then return end aim(e,sizes)
  local hx,hy=x+dx*(half+0.5),y+dy*(half+0.5) make("bulk-inserter",math.floor(hx)+0.5,math.floor(hy)+0.5, dx==1 and 4 or dx==-1 and 12 or dy==1 and 8 or 0)
  local c=make("infinity-chest",math.floor(hx+dx)+0.5,math.floor(hy+dy)+0.5) if c then c.set_infinity_container_filter(1,{name=item,count=100,mode="at-least"}) end end
local rs = kv.rm=="big" and {"big"} or {"big","medium"}
local gs = kv.rm=="big" and {"medium","small"} or {"small","medium"}
local nr=n("rocket",8) for i=1,nr do local x=x0+math.floor((i-0.5)*28/nr)+1+0.5 armed("rocket-turret",x,y0+5.5,1.5,0,1,"rocket",rs) end
local ng=n("gun",10) for i=1,ng do local x=x0+math.floor((i-0.5)*28/ng)+2 armed("gun-turret",x,y0+12,1,0,1,"firearm-magazine",gs) end
for i=1,n("fgun",3) do local y=y0+10+i*14
  armed("gun-turret",x0+2,y,1,1,0,"firearm-magazine",gs) armed("gun-turret",x0+28,y,1,-1,0,"firearm-magazine",gs) end
for i=1,n("frocket",2) do local y=y0+16+i*18
  armed("rocket-turret",x0+2.5,y+0.5,1.5,1,0,"rocket",rs) armed("rocket-turret",x0+27.5,y+0.5,1.5,-1,0,"rocket",rs) end
for i=1,n("cfl",0) do local y=y0+8+i*12 make("asteroid-collector",x0+0.5,y+0.5,12) make("asteroid-collector",x0+W-0.5,y+0.5,4) end
for _,x in ipairs{8,15,22} do local h=make("thruster",x0+x,y0+L-3+0.5)
  if h then local tt={} for a=-2,1 do for b=3,8 do tt[#tt+1]={name="empty-space",position={x0+x+a,y0+L-3+b}} end end s.set_tiles(tt)
  for j,f in ipairs{"thruster-fuel","thruster-oxidizer"} do local pp=make("infinity-pipe",h.position.x+(j==1 and 2.5 or -2.5),h.position.y) if pp then pp.set_infinity_pipe_filter{name=f,percentage=n("fuel",0.1),mode="exactly"} end end end end
for _,x in ipairs{9,20} do for _,y in ipairs{9,23,37,51} do local at=s.find_non_colliding_position("substation",{x0+x,y0+y},8,1,true) if at then s.create_entity{name="substation",position=at,force=F}
  local b=s.find_non_colliding_position("electric-energy-interface",{x0+x,y0+y},8,1,true) if b then local e=s.create_entity{name="electric-energy-interface",position=b,force=F} e.power_production=1e9/60 e.electric_buffer_size=1e10 e.energy=1e10 end end end end
local route=kv.from=="gleba" and {{station="aquilo"},{station="gleba"}} or {{station="gleba"},{station="aquilo"},{station="gleba"},{station="nauvis"}}
for _,r in ipairs(route) do r.wait_conditions={{type="time",compare_type="and",ticks=60}} end
p.schedule={current=tonumber(kv.cur or 1),records=route} p.paused=false
rcon.print(kv.name.." pieces "..#s.find_entities_filtered{force=F}.." weight "..p.weight)

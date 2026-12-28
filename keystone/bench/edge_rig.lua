-- the bench only: a bare hull from Aquilo to the solar system edge, every gun and engine fed for nothing: what the way
-- asks of a ship. Railguns stand on prongs ahead of the bow, four collectors beside them, rocket and gun turrets behind.
-- ARGS: name= rail=N rsize=huge|hugebig rocket=N gun=N fgun=N frocket=N fuel=FILL len= walls=0|1
local kv,F=ARGS.kv,game.forces.player
local function n(k,d) return tonumber(kv[k] or d) end
local p=F.create_space_platform{name=kv.name,planet="aquilo",starter_pack="space-platform-starter-pack"} p.apply_starter_pack()
local s,W,L=p.surface,34,n("len",70)
local x0,y0=-17,-35
local t={} for x=x0,x0+W-1 do for y=y0,y0+L-1 do t[#t+1]={name="space-platform-foundation",position={x,y}} end end s.set_tiles(t)
local RG={[4]={2,10,24,31},[5]={2,10,17,24,31},[6]={2,9,14,20,25,31},[8]={2,6,10,14,19,23,27,31},[10]={2,5,8,11,15,19,23,26,29,32}}
local rail=RG[n("rail",5)]
local pr={} local push=n("push",5)
for _,cx in ipairs(rail) do for dx=-1,1 do for dy=-push,-1 do pr[#pr+1]={name="space-platform-foundation",position={x0+cx+dx,y0+dy}} end end end s.set_tiles(pr)
local function make(name,x,y,d) local e=s.create_entity{name=name,position={x,y},direction=d or 0,force=F} if not e then rcon.print("refused "..name.." "..(x-x0)..","..(y-y0)) end return e end
local function aim(e,sizes) local i=1 for _,z in ipairs(sizes) do for _,k in ipairs{"metallic","carbonic","oxide"} do e.set_priority_target(i,z.."-"..k.."-asteroid") i=i+1 end end e.ignore_unprioritised_targets=true end
local function feed(x,y,d,item) make("bulk-inserter",x,y,d) local dx,dy=0,0 if d==4 then dx=1 elseif d==12 then dx=-1 elseif d==8 then dy=1 else dy=-1 end
  local c=make("infinity-chest",x+dx,y+dy) if c then c.set_infinity_container_filter(1,{name=item,count=100,mode="at-least"}) end end
for _,cx in ipairs(rail) do local e=make("railgun-turret",x0+cx+0.5,y0+2.5-push,0) if e then aim(e,(kv.rsize or "huge")=="huge" and {"huge"} or {"huge","big"}) end
  feed(x0+cx+0.5,y0+5.5-push,8,"railgun-ammo") end
if n("col",4)>0 then for _,cx in ipairs{6,13,20,27} do local hit=false for _,r in ipairs(rail) do if math.abs(r-cx)<3 then hit=true end end if not hit then make("asteroid-collector",x0+cx+0.5,y0+0.5,0) end end end
local function armed(name,x,y,half,dx,dy,item,sizes) local e=make(name,x,y) if not e then return end aim(e,sizes)
  feed(math.floor(x+dx*(half+0.5))+0.5,math.floor(y+dy*(half+0.5))+0.5, dx==1 and 4 or dx==-1 and 12 or dy==1 and 8 or 0, item) end
local nr=n("rocket",8) for i=1,nr do local x=x0+math.floor((i-0.5)*28/nr)+3+0.5 armed("rocket-turret",x,y0+n("rrow",6.5),1.5,0,1,"rocket",{"big"}) end
local ng=n("gun",12) for i=1,ng do local x=x0+math.floor((i-0.5)*28/ng)+4 armed("gun-turret",x,y0+n("grow",12),1,0,1,"firearm-magazine",{"small","medium"}) end
for i=1,n("fgun",3) do local y=y0+10+i*14
  armed("gun-turret",x0+2,y,1,1,0,"firearm-magazine",{"small","medium"}) armed("gun-turret",x0+W-2,y,1,-1,0,"firearm-magazine",{"small","medium"}) end
for i=1,n("frocket",2) do local y=y0+16+i*18
  armed("rocket-turret",x0+2.5,y+0.5,1.5,1,0,"rocket",{"big"}) armed("rocket-turret",x0+W-2.5,y+0.5,1.5,-1,0,"rocket",{"big"}) end
if n("fg",0)==1 then for _,cx in ipairs{6,13,20,27} do for _,dx in ipairs{0,2} do local x,y=x0+cx+dx,y0+4
  local ok=true for _,r in ipairs(rail) do if math.abs(r-(cx+dx-0.5))<2.4 then ok=false end end
  if ok and s.can_place_entity{name="gun-turret",position={x,y},force=F} then armed("gun-turret",x,y,1,0,1,"firearm-magazine",{"small","medium"}) end end end end
if n("walls",1)==1 then for y=y0+3,y0+L-1 do for _,x in ipairs{x0,x0+W-1} do if s.can_place_entity{name="stone-wall",position={x+.5,y+.5},force=F} then make("stone-wall",x+.5,y+.5) end end end end
for _,x in ipairs{9,17,26} do local h=make("thruster",x0+x,y0+L-3+0.5)
  if h then local tt={} for a=-2,1 do for b=3,8 do tt[#tt+1]={name="empty-space",position={x0+x+a,y0+L-3+b}} end end s.set_tiles(tt)
  for j,f in ipairs{"thruster-fuel","thruster-oxidizer"} do local pp=make("infinity-pipe",h.position.x+(j==1 and 2.5 or -2.5),h.position.y) if pp then pp.set_infinity_pipe_filter{name=f,percentage=n("fuel",0.15),mode="exactly"} end end end end
for _,y in ipairs{3,18,34,50,64} do for _,x in ipairs{9,24} do local at=s.find_non_colliding_position("substation",{x0+x,y0+y},8,1,true) if at then s.create_entity{name="substation",position=at,force=F}
  local b=s.find_non_colliding_position("electric-energy-interface",at,8,1,true) if b then local e=s.create_entity{name="electric-energy-interface",position=b,force=F} e.power_production=1e9/60 e.electric_buffer_size=1e10 e.energy=1e10 end end end end
p.schedule={current=1,records={{station="solar-system-edge",wait_conditions={{type="time",compare_type="and",ticks=36000}}}}} p.paused=false
rcon.print(kv.name.." pieces "..#s.find_entities_filtered{force=F}.." weight "..p.weight)

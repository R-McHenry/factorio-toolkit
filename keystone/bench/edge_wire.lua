-- the wires the toolkit cannot draw, and the schedule: what a player does in the hub's window and by wire.
-- The hub's speed (V) to the two pumps behind the tanks; the rounds' belts and the two tanks to the hub; the ship
-- leaves no port until magazines, rockets and both fluids stand high. ARGS: surface V mags rockets fluid [route]
local s=game.surfaces[ARGS.words[1]] local V,M,R,Fl=tonumber(ARGS.words[2]),tonumber(ARGS.words[3]),tonumber(ARGS.words[4]),tonumber(ARGS.words[5])
local hub=s.platform.hub local red=defines.wire_connector_id.circuit_red
local cb=hub.get_or_create_control_behavior() cb.read_contents=false cb.read_speed=true
local nodes={hub} for _,e in pairs(s.find_entities_filtered{type="electric-pole"}) do nodes[#nodes+1]=e end
local function near(a,b) local dx,dy=a.position.x-b.position.x,a.position.y-b.position.y return dx*dx+dy*dy<=81 end
local function wire(to)
  local prev,queue={[1]=0},{1} local i=1
  while queue[i] do local a=queue[i] i=i+1
    if near(nodes[a],to) or (a==1 and math.abs(to.position.x-hub.position.x)<=9 and math.abs(to.position.y-hub.position.y)<=9) then
      if to.get_wire_connector(red,true).connect_to(nodes[a].get_wire_connector(red,true),true) then
        while prev[a]~=0 do local b=prev[a] local x,y=nodes[a].get_wire_connector(red,true),nodes[b].get_wire_connector(red,true)
          if not x.is_connected_to(y) then x.connect_to(y,true) end a=b end
        return true end end
    for b=2,#nodes do if not prev[b] and (near(nodes[a],nodes[b]) or (a==1 and math.abs(nodes[b].position.x-hub.position.x)<=9 and math.abs(nodes[b].position.y-hub.position.y)<=9)) then prev[b]=a queue[#queue+1]=b end end
  end
  return false
end
local function at(x,y,types) return s.find_entities_filtered{position={x-13+.5,y-111+.5},type=types}[1] end
local n=0
-- one belt in each stretch of the two ways (a stretch ends at a splitter)
for _,c in ipairs{{10,64},{31,43},{16,12},{16,74}} do
  local b=at(c[1],c[2],{"transport-belt"})
  if b then local bcb=b.get_or_create_control_behavior() bcb.circuit_enable_disable=false bcb.read_contents=true bcb.read_contents_mode=2 if wire(b) then n=n+1 end
  else rcon.print("no belt at "..c[1]..","..c[2]) end
end
for _,t in pairs(s.find_entities_filtered{name="storage-tank"}) do if wire(t) then n=n+1 end end
for _,p in pairs(s.find_entities_filtered{name="pump"}) do if wire(p) then n=n+1 end
  local pcb=p.get_or_create_control_behavior() pcb.circuit_enable_disable=true pcb.circuit_condition={first_signal={type="virtual",name="signal-V"},comparator="<",constant=V} end
local conds={{type="time",compare_type="and",ticks=3600}}
for _,c in ipairs{{"item","firearm-magazine",M},{"item","rocket",R},{"fluid","thruster-fuel",Fl},{"fluid","thruster-oxidizer",Fl}} do
  conds[#conds+1]={type="circuit",compare_type="and",condition={first_signal={type=c[1],name=c[2]},comparator=">=",constant=c[3]}} end
local recs={{station="aquilo",wait_conditions=conds},{station="solar-system-edge",wait_conditions={{type="time",compare_type="and",ticks=360000}}}}
local cur=1
if ARGS.words[6]=="home" then                        -- the first leg: Nauvis, Gleba, Aquilo, Gleba and home
  recs={} for _,st in ipairs{"gleba","aquilo","gleba","nauvis"} do recs[#recs+1]={station=st,wait_conditions=conds} end cur=4
elseif ARGS.words[6] then recs[1].wait_conditions[1]={type="time",compare_type="and",ticks=tonumber(ARGS.words[6])} end
s.platform.schedule={current=cur,records=recs}
s.platform.paused=false
local sig=hub.get_signals(red,defines.wire_connector_id.circuit_green) or {}
local h={} for _,v in pairs(sig) do h[#h+1]=v.signal.name.."="..v.count end
rcon.print("wired "..n.."; the hub hears "..table.concat(h," "))

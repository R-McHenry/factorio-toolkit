-- The departure gate: the ship does not leave Nauvis while its rounds are low. The belts of the rounds are read
-- ("read whole belt, hold") onto a red wire to the hub, and the stop at Nauvis waits for the wire to say so.
-- Both are a player's clicks. ARGS: surface N [report]
local s=game.surfaces[ARGS.words[1]] local need=tonumber(ARGS.words[2])
local hub=s.platform.hub
local red=defines.wire_connector_id.circuit_red
if ARGS.words[3]~="report" then
  local cb=hub.get_or_create_control_behavior() cb.read_contents=false
  -- one belt in each stretch of the rounds' belts (the freighter's: the assemblers' row, the east way, the west way);
  -- a stretch ends at a splitter, and the wire adds the three up
  local n=0
  -- the wire runs from the hub pole to pole (a wire reaches 9 tiles): the shortest chain to each belt
  local nodes={hub} for _,e in pairs(s.find_entities_filtered{type="electric-pole"}) do nodes[#nodes+1]=e end
  local function near(a,b) local dx,dy=a.position.x-b.position.x,a.position.y-b.position.y return dx*dx+dy*dy<=81 end
  local function wire(to)
    local prev,queue={[1]=0},{1}
    local i=1
    while queue[i] do
      local a=queue[i] i=i+1
      if a~=1 and near(nodes[a],to) or a==1 and near(hub,to) then
        if not to.get_wire_connector(red,true).connect_to(nodes[a].get_wire_connector(red,true),true) then return false end
        while prev[a]~=0 do local b=prev[a] local x,y=nodes[a].get_wire_connector(red,true),nodes[b].get_wire_connector(red,true)
          if not x.is_connected_to(y) and not x.connect_to(y,true) then return false end a=b end
        return true end
      for b=2,#nodes do if not prev[b] and (near(nodes[a],nodes[b]) or a==1 and math.abs(nodes[b].position.x-hub.position.x)<=9 and math.abs(nodes[b].position.y-hub.position.y)<=9) then prev[b]=a queue[#queue+1]=b end end
    end
    return false
  end
  for _,at in ipairs{{10,61},{25,30},{4,30}} do
    local b=s.find_entities_filtered{position={at[1]-12+.5,at[2]-67+.5},type="transport-belt"}[1]
    local bcb=b.get_or_create_control_behavior()
    bcb.circuit_enable_disable=false
    bcb.read_contents=true
    bcb.read_contents_mode=2          -- the whole belt, hold
    if wire(b) then n=n+1 end
  end
  -- the schedule: the stop at Nauvis also waits for the wire
  local sched=s.platform.schedule
  for _,r in ipairs(sched.records) do
    if r.station=="nauvis" then
      r.wait_conditions={{type="time",compare_type="or",ticks=7200},
        {type="circuit",compare_type="and",condition={first_signal={type="item",name="firearm-magazine"},comparator=">=",constant=need}}}
    end
  end
  s.platform.schedule=sched
  rcon.print("wired "..n.." belts; Nauvis waits 120 s and then for "..need.." magazines on them")
end
local sig=hub.get_signals(red,defines.wire_connector_id.circuit_green)
local heard=0 for _,v in pairs(sig or {}) do if v.signal.name=="firearm-magazine" then heard=v.count end end
local real=0
for _,b in pairs(s.find_entities_filtered{type={"transport-belt","underground-belt","splitter"}}) do
  for i=1,b.get_max_transport_line_index() do real=real+b.get_transport_line(i).get_item_count("firearm-magazine") end end
local p=s.platform
rcon.print(helpers.table_to_json{tick=game.tick,at=p.space_location and p.space_location.name,v=p.speed*60,d=p.space_connection and p.distance or -1,heard=heard,real=real,need=need})

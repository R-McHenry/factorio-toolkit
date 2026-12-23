-- At the starter dock, put ordinary construction requests on a parked spider.
-- Like FK carry, only the item request proxy changes. All stacks travel by robot.
local surface, force = game.surfaces.nauvis, game.forces.player
local function reply(t) rcon.print(helpers.table_to_json(t)) end
local spider
for _,e in pairs(surface.find_entities_filtered{
  name="spidertron", force=force, position={14,4}, radius=6
}) do
  if e.entity_label=="kit-spider" then spider=e break end
end
if not spider or spider.autopilot_destination then
  return reply{waiting="kit-spider at starter dock"}
end
local trunk=defines.inventory.spider_trunk
local inv=spider.get_inventory(trunk)
local proxy
for _,p in pairs(surface.find_entities_filtered{
  type="item-request-proxy",position=spider.position,force=force
}) do
  if p.proxy_target==spider then proxy=p break end
end
local put=(proxy and proxy.insert_plan) or {}
local take=(proxy and proxy.removal_plan) or {}
local busy,pending={},{}
for _,plans in ipairs{put,take} do
  for _,plan in pairs(plans) do
    for _,spot in pairs(plan.items.in_inventory or {}) do
      if spot.inventory==trunk then
        busy[spot.stack+1]=true
        pending[plan.id.name]=true
      end
    end
  end
end
local asked, balance={},{}
local function order(name,goal)
  local have=inv.get_item_count(name)
  balance[name]=have
  if pending[name] then return end
  -- Positive quantities are loading targets. Negative quantities give back
  -- up to this many of the recovered supplies to the starter network.
  local load=goal>0
  local need=load and math.max(0,goal-have) or math.min(have,-goal)
  if name=="uranium-fuel-cell" then need=math.min(need,math.max(0,have-2)) end
  local left=need
  local spots={}
  for i=1,#inv do
    if left<=0 then break end
    if not busy[i] then
      local slot=inv[i]
      local room=0
      if load then
        if not slot.valid_for_read and slot.can_set_stack{name=name,count=1} then
          room=prototypes.item[name].stack_size
        end
      elseif slot.valid_for_read and slot.name==name and slot.quality.name=="normal" then
        room=slot.count
      end
      if room>0 then
        local n=math.min(left,room)
        spots[#spots+1]={inventory=trunk,stack=i-1,count=n}
        left=left-n
        busy[i]=true
      end
    end
  end
  if #spots==0 then return end
  local list=load and put or take
  list[#list+1]={id={name=name,quality="normal"},items={in_inventory=spots}}
  asked[name]=(need-left)*(load and 1 or -1)
  pending[name]=true
end
if ARGS.words[1]=="reload" then
  order("storage-chest",-1)
  order("offshore-pump",-1)
  order("heat-pipe",-6)
  order("uranium-fuel-cell",-28)
  order("transport-belt",225)
  order("small-electric-pole",45)
  order("splitter",2)
  order("electric-mining-drill",5)
elseif ARGS.words[1]=="foundry" or ARGS.words[1]=="pit" then
  -- Keep the same drill order alive across the two visits. The first
  -- dispatch installs the presses while the next drills leave the mall.
  if ARGS.words[1]=="foundry" then order("assembling-machine-1",10) end
  order("electric-mining-drill",12)
  order("transport-belt",170)
  order("splitter",1)
  if ARGS.words[1]=="pit" then
    order("assembling-machine-1",3)
    order("small-electric-pole",19)
    order("inserter",24)
  end
elseif ARGS.words[1]=="shuttle" or ARGS.words[1]=="shops" then
  -- One tool shop, five machine presses and four belt and roboport presses.
  order("assembling-machine-1",ARGS.words[1]=="shops" and 10 or 5)
  order("transport-belt",170)
  order("splitter",1)
  order("electric-mining-drill",3)
elseif ARGS.words[1]=="west" or ARGS.words[1]=="westWorks" or ARGS.words[1]=="east" then
  -- Count each reachable ghost once, including jobs in overlapping squares.
  local west=ARGS.words[1]~="east"
  -- Keep the original west manifest for replays already in the field.
  local stops=ARGS.words[1]=="westWorks" and {{-81,39},{-73,63},{-106,62},{-129,67},{-143,75},{-60,26}}
      or west and {{-72,46},{-76,67},{-106,62},{-129,67},{-143,75},{-60,26}}
      or {{12,-24},{48,-24},{68,-6},{283,-53},{269,-25},{249,-41},{246,-10},
          {213,-9},{180,8},{147,9},{114,9},{92,14}}
  local area=west and {{-163,6},{-39,95}} or {{-7,-73},{306,37}}
  local jobs={}
  for _,e in pairs(surface.find_entities_filtered{type="entity-ghost",force=force,area=area}) do
    local p=e.position
    for _,q in ipairs(stops) do
      if math.abs(math.floor(p.x)-q[1])<=18 and math.abs(math.floor(p.y)-q[2])<=18 then
        local k=e.ghost_name
        jobs[k]=(jobs[k] or 0)+1
        break
      end
    end
  end
  local function load(name,limit)
    local count=math.min(limit,jobs[name] or 0)
    if count>0 then order(name,count) end
  end
  load("assembling-machine-1",west and 10 or 2)
  load("electric-mining-drill",west and 9 or 5)
  load("inserter",30)
  load("small-electric-pole",18)
  load("stone-furnace",16)
  load("splitter",2)
  load("transport-belt",west and 110 or 170)
else
  return reply{error="expected reload, foundry, pit, shuttle, shops, west, westWorks or east"}
end
if next(asked) then
  if proxy then
    proxy.insert_plan=put
    if #take>0 then proxy.removal_plan=take end
  else
    proxy=surface.create_entity{name="item-request-proxy",position=spider.position,
      force=force,target=spider,modules=put,removal_plan=take}
    if not proxy then return reply{error="no request proxy"} end
  end
end
reply{dock=ARGS.words[1],at=spider.position,asked=asked,aboard=balance}

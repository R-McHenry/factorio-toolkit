-- Batch the same furnace output orders as 'carry out'. Look only at
-- real plate stacks on the silo network. Leave belt feeds and ore alone.
local s,f=game.surfaces.nauvis,game.forces.player
local net=s.find_logistic_network_by_position({297.5,76.5},f)
local report={tick=game.tick,orders={},idle=net.available_construction_robots}
local stock={['copper-plate']=520,['iron-plate']=1150,['steel-plate']=720}
local id=defines.inventory.crafter_output or defines.inventory.assembling_machine_output
local lists,remaining={},{}
for k,goal in pairs(stock) do
  lists[k]={}
  remaining[k]=goal-net.get_item_count(k)
end
-- Include furnaces outside the orange square but served by the same ports.
local function covered(p)
  for _,e in pairs(s.find_entities_filtered{force=f,name='roboport',position=p,radius=79}) do
    local c=e.logistic_cell
    if c and c.transmitting and c.logistic_network==net and
       math.abs(e.position.x-p.x)<c.construction_radius and
       math.abs(e.position.y-p.y)<c.construction_radius then return true end
  end
end
for _,e in pairs(s.find_entities_filtered{force=f,type='furnace'}) do
  local inv=e.get_inventory(id)
  local st=inv and inv[1]
  if st and st.valid_for_read and lists[st.name] and remaining[st.name]>0
    and st.count>=68 and st.quality.name=='normal' then
    local p=e.position
    if s.count_entities_filtered{force=f,position=p,type='item-request-proxy',limit=1}==0 and covered(p) then
      local score=(p.x-280)^2+(p.y-55)^2
      table.insert(lists[st.name],{entity=e,count=st.count,d=score})
    end
  end
end
local budget=math.min(570,math.max(0,(report.idle-140)*2))
for _,name in ipairs{'copper-plate','steel-plate','iron-plate'} do
  local l=lists[name]
  table.sort(l,function(a,b)
    if a.d~=b.d then return a.d<b.d end
    return a.entity.unit_number<b.entity.unit_number
  end)
  local sum=0
  for _,c in ipairs(l) do
    local amount=math.min(remaining[name]-sum,budget,c.count-16)
    if amount<15 then break end
    local plan={id={name=name,quality='normal'},items={in_inventory={{inventory=id,stack=0,count=amount}}}}
    local job=s.create_entity{name='item-request-proxy',position=c.entity.position,force=f,
                              target=c.entity,modules={},removal_plan={plan}}
    if job then sum=sum+amount budget=budget-amount end
  end
  report.orders[name]={available=#l,asked=sum}
end
rcon.print(helpers.table_to_json(report))

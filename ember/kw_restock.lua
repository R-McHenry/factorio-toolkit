-- game --file kw_restock.lua RECIPE ITEM TARGET X,Y [X,Y ...]
-- Put a normal construction request on an installed machine. Leave every
-- existing request intact. Belts keep feeding it while the robots fly.
local s,f=game.surfaces.nauvis,game.forces.player
local args=ARGS.words
local recipe,item,limit=args[1],args[2],tonumber(args[3])
-- @lab uses the lab input inventory, retaining its per-pack slot filters.
local lab=recipe=="@lab"
-- @boiler requests fuel in the installed burner, with no recipe change.
local boiler=recipe=="@boiler"
local id=boiler and defines.inventory.fuel or lab and defines.inventory.lab_input or defines.inventory.crafter_input or defines.inventory.assembling_machine_input
assert(#args>=4 and (boiler or lab or prototypes.recipe[recipe]) and prototypes.item[item])
assert(limit>=1 and limit<=prototypes.item[item].stack_size and limit%1==0)
local function fill(key)
  local x,y=key:match("^(-?%d+),(-?%d+)$")
  assert(x and y,key)
  local e
  for _,a in pairs(s.find_entities_filtered{force=f,position={tonumber(x)+0.5,tonumber(y)+0.5},type=boiler and "boiler" or lab and "lab" or "assembling-machine"}) do
    if lab or boiler then e=a break end
    local r=a.get_recipe()
    if r and r.name==recipe then e=a break end
  end
  if not e then return {skip="machine"} end
  local inv=e.get_inventory(id)
  local have=inv.get_item_count(item)
  if have*2>=limit then return {held=have} end
  local proxy,plans,occupied=nil,{},{}
  for _,p in pairs(s.find_entities_filtered{position=e.position,type="item-request-proxy",force=f}) do
    if p.proxy_target==e then
      proxy=p
      plans=p.insert_plan or {}
      for _,plan in pairs(plans) do
        for _,spot in pairs(plan.items.in_inventory or {}) do
          if spot.inventory==id then
            if plan.id.name==item then return {held=have,pending=true} end
            occupied[spot.stack]=true
          end
        end
      end
    end
  end
  if e.status==defines.entity_status.full_output then return {held=have,skip="output"} end
  for i=1,#inv do
    local st=inv[i]
    local filter=lab and inv.supports_filters() and inv.get_filter(i)
    local allowed=not filter or (type(filter)=='string' and filter or filter.name)==item
    if allowed and not occupied[i-1] and ((st.valid_for_read and st.name==item and st.quality.name=="normal")
        or (not st.valid_for_read and st.can_set_stack{name=item,count=1})) then
      local n=limit-have
      local spot={inventory=id,stack=i-1,count=n}
      plans[#plans+1]={id={name=item,quality="normal"},items={in_inventory={spot}}}
      if proxy then
        proxy.insert_plan=plans
      else
        assert(s.create_entity{name="item-request-proxy",position=e.position,force=f,target=e,modules=plans})
      end
      return {held=have,asked=n,slot=i-1}
    end
  end
  return {skip="slot"}
end
local result={}
for i=4,#args do result[args[i]]=fill(args[i]) end
rcon.print(helpers.table_to_json{stock=item,recipe=recipe,sites=result})

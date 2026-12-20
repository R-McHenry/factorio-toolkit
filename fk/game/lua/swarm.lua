-- One observation only. No event handlers or changes to game state.
local s, f = game.get_surface(@SURFACE@), game.forces[@FORCE@]
local networks, robots, ports, phase = {}, {}, {}, {}
local item = @ITEM@
local jobs = {}
local function count(list)
  local total = 0
  for _, v in pairs(list or {}) do
    if v.name == item and (v.quality or 'normal') == 'normal' then total = total + v.count end
  end
  return total
end
local function unique_points(net)
  local points, seen = {}, {}
  for _, list in pairs({net.provider_points,net.storage_points,net.requester_points}) do
    for _, p in pairs(list) do
      local key = tostring(p.owner.unit_number)..':'..p.logistic_member_index
      if not seen[key] then points[#points+1] = p seen[key] = true end
    end
  end
  return points
end
local function targeted(points, field)
  local total, rows = 0, {}
  for _, point in pairs(points) do
    local amount = count(point[field])
    if amount > 0 then
      local e = point.owner
      rows[#rows+1] = {name=e.name,x=e.position.x,y=e.position.y,count=amount}
      total = total + amount
    end
  end
  return total, rows
end
if item then
  local function job(e, kind, amount)
    local ids = {}
    for _, net in pairs(s.find_logistic_networks_by_construction_area(e.position, f)) do
      ids[#ids+1] = net.network_id
    end
    table.sort(ids)
    jobs[#jobs+1] = {x=e.position.x,y=e.position.y,kind=kind,count=amount,networks=ids}
  end
  for _, e in pairs(s.find_entities_filtered{force=f,to_be_upgraded=true}) do
    local proto, q = e.get_upgrade_target()
    local it = proto and (proto.items_to_place_this or {})[1]
    if it and it.name == item and (not q or q.name=='normal') then job(e,'upgrade',it.count or 1) end
  end
  for _, e in pairs(s.find_entities_filtered{force=f,type={'entity-ghost','tile-ghost','item-request-proxy'}}) do
    local amount = 0
    if e.type ~= 'item-request-proxy' then
      local it = (e.ghost_prototype.items_to_place_this or {})[1]
      if it and it.name == item and e.quality.name == 'normal' then amount = it.count or 1 end
    end
    if e.type ~= 'tile-ghost' then amount = amount + count(e.item_requests) end
    if amount > 0 then job(e,e.type,amount) end
  end
end
for _, net in pairs(f.logistic_networks[s.name] or {}) do
  local n = {id=net.network_id, construction=net.all_construction_robots,
    logistics=net.all_logistic_robots, available_construction=net.available_construction_robots,
    available_logistics=net.available_logistic_robots}
  if item then
    n.stock = net.get_item_count(item)
    n.supply = net.get_supply_counts(item)
    local points = unique_points(net)
    n.pickup, n.pickup_points = targeted(points, 'targeted_items_pickup')
    n.delivery, n.delivery_points = targeted(points, 'targeted_items_deliver')
  end
  networks[#networks+1] = n
  for _, c in pairs(net.cells) do
    local p = c.owner.position
    ports[#ports+1] = {network=n.id,x=p.x,y=p.y,radius=c.construction_radius,
      mobile=c.mobile,charging=c.charging_robot_count,waiting=c.to_charge_robot_count}
    for _, r in pairs(c.to_charge_robots) do phase[r.unit_number]='waiting' end
    for _, r in pairs(c.charging_robots) do phase[r.unit_number]='charging' end
  end
end
local names = {}
for name, id in pairs(defines.robot_order_type) do names[id] = name end
local function target(e)
  if e and e.valid then
    return {name=e.type=='entity-ghost' and e.ghost_name or e.name,x=e.position.x,y=e.position.y}
  end
end
for _, r in pairs(s.find_entities_filtered{force=f,type={'construction-robot','logistic-robot'}}) do
  local cargo = r.get_inventory(defines.inventory.robot_cargo)
  local net = r.logistic_network
  local orders = {}
  for _, o in ipairs(r.robot_order_queue) do
    local it = o.target_item
    local item_id = it and {name=it.name.name,quality=it.quality and it.quality.name}
    orders[#orders+1] = {kind=names[o.type] or 'unknown',target=target(o.target),
      secondary=target(o.secondary_target),place=o.item_to_place,item=item_id,count=o.target_count}
  end
  robots[#robots+1] = {orders=orders,id=r.unit_number,kind=r.type,x=r.position.x,y=r.position.y,
    network=net and net.network_id,energy=r.energy,cargo=cargo and cargo.get_contents(),
    state=phase[r.unit_number] or (cargo and not cargo.is_empty() and 'carrying' or 'unknown')}
end
helpers.write_file('fk/@TAG@.json',helpers.table_to_json{tick=game.tick,surface=s.name,
  force=f.name,item=item,jobs=jobs,networks=networks,ports=ports,robots=robots},false)
rcon.print(#robots)

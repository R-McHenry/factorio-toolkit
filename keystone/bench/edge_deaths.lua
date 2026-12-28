-- the bench only: what destroys the railguns, read from the game as it happens. ARGS: install | report
storage.ed=storage.ed or {}
if ARGS.words[1]=="install" then
  local function near(s,p) local o={} for _,a in pairs(s.find_entities_filtered{type="asteroid",position=p,radius=14}) do o[#o+1]={a.name,math.floor((a.position.x-p.x)*10)/10,math.floor((a.position.y-p.y)*10)/10} end return o end
  script.on_event(defines.events.on_entity_damaged,function(e)
    local t=e.entity local s=t.surface local p=t.position local c=e.cause
    local r={tick=e.tick,ship=s.platform and s.platform.name,x=math.floor(p.x+13),y=math.floor(p.y+111),dmg=math.floor(e.final_damage_amount),hp=math.floor(e.final_health),
      type=e.damage_type.name,cause=c and c.valid and c.name or "?",force=e.force and e.force.name,d=s.platform and s.platform.space_connection and s.platform.distance or -1,v=s.platform and s.platform.speed*60}
    if c and c.valid then r.cx=math.floor((c.position.x-p.x)*10)/10 r.cy=math.floor((c.position.y-p.y)*10)/10 end
    local inv=t.get_inventory(defines.inventory.turret_ammo) r.ammo=inv.get_item_count() r.energy=math.floor(t.energy/1e6)
    if e.final_health<=0 then r.near=near(s,p) end
    table.insert(storage.ed,r)
  end,{{filter="name",name="railgun-turret"}})
  storage.ed={}
  rcon.print("watching the railguns")
else
  rcon.print(helpers.table_to_json(storage.ed))
end

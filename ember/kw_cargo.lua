-- One bounded player logistics or schedule edit. No persistent handler.
-- Rockets take their payloads from the ground network using the silo's
-- automatic requests. No inventory is inserted, removed or teleported.
local cmd = ARGS.words[1]
local f = game.forces.player
local function report(t)
  t.operation = cmd
  rcon.print(helpers.table_to_json(t))
end
local ship
for _,p in pairs(f.platforms) do
  if p.valid and p.name == "Kilnway" then ship=p break end
end
if not ship or not ship.hub or not ship.hub.valid then
  return report{waiting="hub"}
end
local s,hub = ship.surface,ship.hub
if s.name ~= "platform-1" then
  return report{error="unexpected platform",surface=s.name}
end
local stock = hub.get_inventory(defines.inventory.hub_main)
local function count(n) return stock.get_item_count(n) end
local function entities(name)
  return s.find_entities_filtered{name=name,force=f}
end

if cmd == "supply" then
  hub.request_missing_construction_materials=true
  local silos=0
  for _,x in ipairs{297,311} do
    local silo=game.surfaces.nauvis.find_entity("rocket-silo",{x+.5,76.5})
    if silo then
      if not silo.use_transitional_requests then silo.use_transitional_requests=true end
      silos=silos+1
    end
  end
  return report{automatic=hub.request_missing_construction_materials,silos=silos,surface=s.name}
elseif cmd == "filters" then
  -- A collector full of the wrong chunks would starve its adjacent crusher.
  local set=0
  for _,e in pairs(entities("asteroid-collector")) do
    local x=e.position.x
    local kind=x<0 and "oxide" or (x>2 and "carbonic" or "metallic")
    if e.filter_slot_count>0 then
      e.set_filter(1,kind.."-asteroid-chunk")
      set=set+1
    end
  end
  -- The ground plan sets the pad request. If the pad did not stand yet,
  -- or the generic request missed its requester point, install it once.
  local pad=game.surfaces.nauvis.find_entity("cargo-landing-pad",{311,91})
  local whiteRequest=0
  if pad and pad.valid then
    local point=pad.get_logistic_point(defines.logistic_member_index.cargo_landing_pad_requester)
    if point then
      for _,entry in pairs(point.filters or {}) do
        if entry.name=="space-science-pack" then whiteRequest=entry.count end
      end
      if whiteRequest==0 then
        local sec=point.sections[1] or point.add_section()
        if sec and sec.is_manual and sec.filters_count==0 then
          sec.set_slot(1,{value={type="item",name="space-science-pack",quality="normal",comparator="="},min=600})
        end
      end
    end
  end
  return report{collectors=set,padRequest=whiteRequest,white=count("space-science-pack"),iron=count("iron-ore"),
                ice=count("ice"),carbon=count("carbon"),rounds=count("piercing-rounds-magazine")}
elseif cmd == "stores" then
  -- Explicit ammunition and repair loads are permitted for consumables. Building orders
  -- continue to use the native missing-construction-materials queue.
  local sections=hub.get_logistic_point(defines.logistic_member_index.space_platform_hub_requester)
      or hub.get_logistic_sections()
  if not sections then return report{error="hub has no logistic sections"} end
  local section=sections.add_section()
  if not section then
    for _,candidate in pairs(sections.sections) do
      if candidate.is_manual and candidate.filters_count==0 then section=candidate break end
    end
  end
  if not section then return report{error="no spare request section"} end
  local function request(k,n,amount)
    -- A 100-magazine minimum blocked every shipment on a 50-magazine rocket.
    local capacity=math.floor(1000000/prototypes.item[n].weight)
    section.set_slot(k,{value={type="item",name=n,quality="normal",comparator="="},
                       min=amount,minimum_delivery_count=math.min(100,capacity,amount),import_from="nauvis"})
  end
  request(1,"piercing-rounds-magazine",700)
  request(2,"repair-pack",10)
  return report{slots=section.filters_count,rounds=count("piercing-rounds-magazine"),repairs=count("repair-pack")}
elseif cmd == "depart" or cmd == "roundtrip" or cmd == "loaded" then
  -- A single return journey. A home station in the schedule latches
  -- the command off, even if further polls find a fully loaded ship.
  local round=cmd~="depart"
  local at=ship.space_location and ship.space_location.name
  local schedule=ship.schedule
  local target=schedule and schedule.records and schedule.records[1] and schedule.records[1].station
  if round and at=="vulcanus" and target=="vulcanus" then
    ship.schedule={current=1,records={{station="nauvis"}}}
    ship.paused=false
    return report{homebound=true,at=at,ammo=count("piercing-rounds-magazine")}
  end
  if at~="nauvis" or target=="vulcanus" or (round and target=="nauvis") then
    return report{at=at,speed=ship.speed,underway=true}
  end
  local thruster=entities("thruster")[1]
  if not thruster then return report{waiting="thruster"} end
  local armed=0
  for _,e in pairs(entities("gun-turret")) do
    local ammo=e.get_inventory(defines.inventory.turret_ammo)
    if ammo and ammo.get_item_count("piercing-rounds-magazine")>=2 then armed=armed+1 end
  end
  local fuel=thruster.get_fluid_count("thruster-fuel")
  local oxidizer=thruster.get_fluid_count("thruster-oxidizer")
  -- A full thruster can coast back to Nauvis before the first rocks.
  -- Count the separate tanks after the fluids have equalized.
  local reserve,oxygen=0,0
  for _,tank in pairs(entities("storage-tank")) do
    reserve=reserve+tank.get_fluid_count("thruster-fuel")
    oxygen=oxygen+tank.get_fluid_count("thruster-oxidizer")
  end
  local ready=f.technologies["planet-discovery-vulcanus"].researched
      and armed>=12 and count("piercing-rounds-magazine")>=(cmd=="loaded" and 1220 or round and 1170 or 500) and count("repair-pack")>=5
      and reserve>=16000 and oxygen>=16000 and fuel>=100 and oxidizer>=100 and #entities("asteroid-collector")>=3
      and #entities("solar-panel")>=31
  if ready then
    -- Same one-stop order as FK's platform.lua go.
    ship.schedule={current=1,records={{station="vulcanus"}}}
    ship.paused=false
  end
  return report{scheduled=ready,armed=armed,fuel=fuel,oxidizer=oxidizer,reserve=reserve,oxygen=oxygen,
                ammo=count("piercing-rounds-magazine"),repairs=count("repair-pack")}
end
return report{error="unknown order"}

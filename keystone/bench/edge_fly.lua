-- one line of the flight. ARGS: surface
local s=game.surfaces[ARGS.words[1]] local F=game.forces.player
if not (s and s.valid and s.platform and s.platform.hub) then rcon.print(helpers.table_to_json{tick=game.tick,lost=true}) return end
local p=s.platform local h=p.hub.get_inventory(defines.inventory.hub_main)
local o={tick=game.tick,v=p.speed*60,d=p.space_connection and p.distance or -1,at=p.space_location and p.space_location.name,way=p.space_connection and p.space_connection.name,hub=math.floor(p.hub.health)}
local st=F.get_item_production_statistics(s)
o.made={} o.used={} for _,n in ipairs{"firearm-magazine","rocket","iron-ore","carbon","sulfur","ice","calcite","explosives"} do o.made[n]=st.input_counts[n] or 0 o.used[n]=st.output_counts[n] or 0 end
o.by={} o.hurt=0 for _,e in pairs(s.find_entities_filtered{force=F}) do if e.is_entity_with_health and e.type~="entity-ghost" then o.by[e.name]=(o.by[e.name] or 0)+1 if e.health<e.max_health then o.hurt=o.hurt+(e.max_health-e.health) end end end
o.ghosts=#s.find_entities_filtered{type="entity-ghost"} o.tileghosts=#s.find_entities_filtered{type="tile-ghost"} o.tiles=s.count_tiles_filtered{name="space-platform-foundation"}
local m,k=0,0
for _,b in pairs(s.find_entities_filtered{type={"transport-belt","underground-belt","splitter"}}) do for l=1,b.get_max_transport_line_index() do local t=b.get_transport_line(l) m=m+t.get_item_count("firearm-magazine") k=k+t.get_item_count("rocket") end end
o.belt_mags=m o.belt_rkts=k
local dry,drr,tm,tr=0,0,0,0
for _,e in pairs(s.find_entities_filtered{name="gun-turret"}) do local c=e.get_inventory(defines.inventory.turret_ammo).get_item_count() tm=tm+c if c==0 then dry=dry+1 end end
for _,e in pairs(s.find_entities_filtered{name="rocket-turret"}) do local c=e.get_inventory(defines.inventory.turret_ammo).get_item_count() tr=tr+c if c==0 then drr=drr+1 end end
o.dry=dry o.dry_r=drr o.turret_mags=tm o.turret_rkts=tr
o.tank={} for _,t in pairs(s.find_entities_filtered{name="storage-tank"}) do for kk,v in pairs(t.get_fluid_contents()) do o.tank[kk]=math.floor(v) end end
o.lane={} for n,x in pairs{m=7,c=13,o=21} do local b=s.find_entities_filtered{position={x-13+.5,32-111+.5},type="transport-belt"}[1] if b then local c=0 for l=1,2 do for _,i in pairs(b.get_transport_line(l).get_contents()) do c=c+i.count end end o.lane[n]=c end end
local re=s.find_entities_filtered{name="nuclear-reactor"}[1] o.temp=re and math.floor(re.temperature) o.cells=h.get_item_count("uranium-fuel-cell") o.spent=h.get_item_count("depleted-uranium-fuel-cell")
o.free=h.count_empty_stacks() o.spare={} for _,i in pairs(h.get_contents()) do o.spare[i.name]=i.count end
local pole=s.find_entities_filtered{name="medium-electric-pole"}[1]
if pole then local es=pole.electric_network_statistics local d=0 for n in pairs(es.input_counts) do d=d+es.get_flow_count{name=n,category="input",precision_index=defines.flow_precision_index.one_minute,count=false} end o.mw=d*60/1e6 end
o.chunk={m=0,c=0,o=0}
for _,b in pairs(s.find_entities_filtered{type={"transport-belt","underground-belt","splitter"}}) do for l=1,b.get_max_transport_line_index() do local t=b.get_transport_line(l)
  for n,x in pairs{m="metallic",c="carbonic",o="oxide"} do o.chunk[n]=o.chunk[n]+t.get_item_count(x.."-asteroid-chunk") end end end
o.crafts={} o.stat={}
for _,e in pairs(s.find_entities_filtered{type="assembling-machine"}) do local r=e.get_recipe() if r then local key=r.name o.crafts[key]=(o.crafts[key] or 0)+e.products_finished
  local sn="?" for k,v in pairs(defines.entity_status) do if v==e.status then sn=k end end o.stat[key..":"..sn]=(o.stat[key..":"..sn] or 0)+1 end end
-- what has gone since the last reading, by place: a piece rebuilt in between has another unit number
storage.aq=storage.aq or {}
local was=storage.aq[s.index] or {}
local now={}
for _,e in pairs(s.find_entities_filtered{force=F}) do if e.is_entity_with_health and e.type~="entity-ghost" and e.unit_number and e.name~="cargo-pod" then now[e.unit_number]={math.floor(e.position.x+13),math.floor(e.position.y+111),e.name} end end
o.gone={} for u,v in pairs(was) do if not now[u] then o.gone[#o.gone+1]=v end end
storage.aq[s.index]=now
o.rail=F.get_item_production_statistics(s).output_counts["railgun-ammo"] or 0
o.rg=s.count_entities_filtered{name="railgun-turret"} o.hub_rounds=h.get_item_count("railgun-ammo")
local br=0 for _,b in pairs(s.find_entities_filtered{type={"transport-belt","underground-belt","splitter"}}) do for l=1,b.get_max_transport_line_index() do br=br+b.get_transport_line(l).get_item_count("railgun-ammo") end end o.belt_rounds=br
local tr_=0 for _,e in pairs(s.find_entities_filtered{name="railgun-turret"}) do tr_=tr_+e.get_inventory(defines.inventory.turret_ammo).get_item_count() end o.rg_rounds=tr_
-- every railgun by name (unit number), column and health, and the big rocks on or just ahead of the bow
o.rgh={} for _,e in pairs(s.find_entities_filtered{name="railgun-turret"}) do o.rgh[#o.rgh+1]={e.unit_number,math.floor(e.position.x+13),math.floor(e.health),math.floor(e.energy/1e5)/10} end
o.rocks={} for _,a in pairs(s.find_entities_filtered{type="asteroid",area={{-18,-111-25},{25,-111+14}}}) do o.rocks[#o.rocks+1]={a.name:match("^(%a+)"),math.floor(a.position.x+13),math.floor(a.position.y+111),math.floor(a.health)} end
o.drypos={} for _,e in pairs(s.find_entities_filtered{name="gun-turret"}) do if e.get_inventory(defines.inventory.turret_ammo).is_empty() then o.drypos[#o.drypos+1]={math.floor(e.position.x+13),math.floor(e.position.y+111)} end end
local kills={} for n,v in pairs(F.get_kill_count_statistics(s).input_counts) do if n:find("asteroid") then kills[n]=v end end o.kills=kills
rcon.print(helpers.table_to_json(o))

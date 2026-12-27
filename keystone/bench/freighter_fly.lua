-- one line of the flight. ARGS: surface [home|out]
local s=game.surfaces[ARGS.words[1]]
local F=game.forces.player
local o={tick=game.tick}
if not (s and s.valid and s.platform and s.platform.hub) then rcon.print(helpers.table_to_json{tick=game.tick,lost=true}) return end
local p=s.platform local h=p.hub.get_inventory(defines.inventory.hub_main)
o.v=p.speed*60 o.d=p.space_connection and p.distance or -1 o.at=p.space_location and p.space_location.name o.way=p.space_connection and (p.space_connection.from.name) or nil
o.weight=p.weight
o.hub=p.hub.health
o.pieces=0 o.hurt=0 o.damaged={} o.by={}
for _,e in pairs(s.find_entities_filtered{force=F}) do if e.is_entity_with_health and e.type~="entity-ghost" then o.pieces=o.pieces+1 o.by[e.name]=(o.by[e.name] or 0)+1
  if e.health<e.max_health then o.hurt=o.hurt+e.max_health-e.health o.damaged[#o.damaged+1]=e.name.." "..(e.position.x+12).."," ..(e.position.y+67).." "..math.floor(e.health) end end end
o.ghosts=#s.find_entities_filtered{type="entity-ghost"} o.tileghosts=#s.find_entities_filtered{type="tile-ghost"} o.tiles=s.count_tiles_filtered{name="space-platform-foundation"} o.walls=s.count_entities_filtered{name="stone-wall"} o.spare={tiles=p.hub.get_inventory(defines.inventory.hub_main).get_item_count("space-platform-foundation")}
local m,ta,dry=0,0,0
for _,b in pairs(s.find_entities_filtered{type={"transport-belt","underground-belt","splitter"}}) do for l=1,b.get_max_transport_line_index() do for _,i in pairs(b.get_transport_line(l).get_contents()) do if i.name=="firearm-magazine" then m=m+i.count end end end end
for _,e in pairs(s.find_entities_filtered{name="gun-turret"}) do local c=e.get_inventory(defines.inventory.turret_ammo).get_item_count() ta=ta+c if c==0 then dry=dry+1 end end
o.belt_mags=m o.turret_mags=ta o.dry=dry
o.hold={} for _,i in pairs(h.get_contents()) do o.hold[i.name]=i.count end o.free=h.count_empty_stacks()
o.tank={} for _,t in pairs(s.find_entities_filtered{name="storage-tank"}) do for k,v in pairs(t.get_fluid_contents()) do o.tank[k]=math.floor(v) end end
local st=F.get_item_production_statistics(s) o.made={} for _,n in ipairs{"firearm-magazine","calcite","iron-ore"} do o.made[n]=st.input_counts[n] or 0 end o.used_mags=st.output_counts["firearm-magazine"] or 0
local k=F.get_kill_count_statistics(s).input_counts o.kills=0 for n,v in pairs(k) do if n:find("asteroid") then o.kills=o.kills+v end end
local pad=game.surfaces.nauvis.find_entities_filtered{name="cargo-landing-pad"}[1]
o.pad={} if pad then local inv=pad.get_inventory(defines.inventory.cargo_landing_pad_main) for _,i in pairs(inv.get_contents()) do o.pad[i.name]=(o.pad[i.name] or 0)+i.count end inv.clear() end   -- the base takes what lands
local pow=s.find_entities_filtered{name="medium-electric-pole"}[1]
if pow then local es=pow.electric_network_statistics local d=0 for n in pairs(es.input_counts) do d=d+es.get_flow_count{name=n,category="input",precision_index=defines.flow_precision_index.five_seconds,count=false} end o.mw=d*60/1000000 end
o.ast=s.count_entities_filtered{type="asteroid"}
-- freight is a stand-in: "home" at Vulcanus takes the outward load away and puts the homeward one in (calcite 4,500,
-- carbide 1,000, packs 500); "out" at Nauvis puts 105 slots of steel aboard, what Vulcanus is built of
if ARGS.words[2]=="home" then o.took=h.remove{name="steel-plate",count=100000} o.loaded={h.insert{name="calcite",count=4500},h.insert{name="tungsten-carbide",count=1000},h.insert{name="metallurgic-science-pack",count=500}} end
if ARGS.words[2]=="out" then o.loaded={h.insert{name="steel-plate",count=10500}} end
rcon.print(helpers.table_to_json(o))

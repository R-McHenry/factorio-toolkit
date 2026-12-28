local F=game.forces.player local out={tick=game.tick}
for _,p in pairs(F.platforms) do if p.valid and p.hub then local s=p.surface
  local o={v=p.speed*60,d=p.space_connection and p.distance or -1,at=p.space_location and p.space_location.name,n=0,c={},tiles=s.count_tiles_filtered{name="space-platform-foundation"}}
  for _,e in pairs(s.find_entities_filtered{name="asteroid-collector"}) do local inv=e.get_inventory(defines.inventory.chest)
    for _,i in pairs(inv.get_contents()) do local k=i.name:match("(%a+)%-asteroid") if k then o.c[k]=(o.c[k] or 0)+i.count end end inv.clear() end
  o.by={} for _,e in pairs(s.find_entities_filtered{force=F}) do if e.is_entity_with_health and e.type~="entity-ghost" then o.n=o.n+1 o.by[e.name]=(o.by[e.name] or 0)+1 end end
  local st=F.get_item_production_statistics(s) o.mag=st.output_counts["firearm-magazine"] or 0 o.rkt=st.output_counts["rocket"] or 0 o.rail=st.output_counts["railgun-ammo"] or 0
  o.kills={} for n,v in pairs(F.get_kill_count_statistics(s).input_counts) do if n:find("asteroid") then o.kills[n]=v end end
  o.hub=math.floor(p.hub.health)
  o.rg={} for _,e in pairs(s.find_entities_filtered{name="railgun-turret"}) do local st="?" for k,v in pairs(defines.entity_status) do if v==e.status then st=k end end
    o.rg[#o.rg+1]={st,math.floor(e.energy/1e6),e.get_inventory(defines.inventory.turret_ammo).get_item_count(),math.floor(e.health)} end
  out[p.name]=o end end
rcon.print(helpers.table_to_json(out))

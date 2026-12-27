-- one reading of every rig platform: pieces, damage, rounds and rockets used, kills, the collectors' catch (emptied)
local F=game.forces.player local out={}
for _,p in pairs(F.platforms) do if p.valid and p.hub then local s=p.surface
  local o={v=p.speed*60,d=p.space_connection and p.distance or -1,at=p.space_location and p.space_location.name,way=p.space_connection and p.space_connection.name,n=0,hurt=0,c={}}
  for _,e in pairs(s.find_entities_filtered{name="asteroid-collector"}) do local inv=e.get_inventory(defines.inventory.chest)
    for _,i in pairs(inv.get_contents()) do local k=i.name:match("(%a+)%-asteroid") if k then o.c[k]=(o.c[k] or 0)+i.count end end inv.clear() end
  for _,e in pairs(s.find_entities_filtered{force=F}) do if e.is_entity_with_health then o.n=o.n+1 o.hurt=o.hurt+(e.max_health-e.health) end end
  local st=F.get_item_production_statistics(s) o.mag=st.output_counts["firearm-magazine"] or 0 o.rkt=st.output_counts["rocket"] or 0
  o.by={} for _,e in pairs(s.find_entities_filtered{force=F,type={'ammo-turret','asteroid-collector','thruster'}}) do o.by[e.name]=(o.by[e.name] or 0)+1 end
  o.kills={} for n,v in pairs(F.get_kill_count_statistics(s).input_counts) do if n:find("asteroid") then o.kills[n]=v end end
  out[p.name]=o end end
rcon.print(helpers.table_to_json(out))

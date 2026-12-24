local s=game.surfaces[1] local st={} for n,v in pairs(defines.entity_status) do st[v]=n end
local t={} for _,e in pairs(s.find_entities_filtered{type={'furnace','mining-drill'},force='player'}) do local r='?' if e.type=='furnace' then local rr=e.get_recipe() or e.previous_recipe r=rr and (type(rr)=='string' and rr or rr.name and (type(rr.name)=='string' and rr.name or rr.name.name)) or '-' else r=e.mining_target and e.mining_target.name or '-' end
local k=e.name..' '..r..' '..math.floor(e.position.x/40)*40 ..','..math.floor(e.position.y/40)*40 t[k]=t[k] or {} local q=st[e.status] or '-' t[k][q]=(t[k][q] or 0)+1 end
for k,v in pairs(t) do rcon.print(k..' '..serpent.line(v)) end

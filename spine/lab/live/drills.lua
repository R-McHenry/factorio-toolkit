local n={} for k,v in pairs(defines.entity_status) do n[v]=k end
local s=game.surfaces.nauvis
local by={}
for _,e in pairs(s.find_entities_filtered{type="mining-drill"}) do
  local bx=math.floor(e.position.x/60)*60 local by_=math.floor(e.position.y/60)*60
  local t=e.mining_target and e.mining_target.name or "-"
  local k=bx..","..by_ by[k]=by[k] or {} local q=t.."/"..n[e.status] by[k][q]=(by[k][q] or 0)+1
end
for k,v in pairs(by) do rcon.print(k.." "..serpent.line(v)) end
for _,r in pairs(s.find_entities_filtered{name="nuclear-reactor"}) do rcon.print("reactor "..r.position.x..","..r.position.y.." "..n[r.status].." T "..math.floor(r.temperature).." fuel "..serpent.line(r.get_fuel_inventory().get_contents())) end
local t={} for _,e in pairs(s.find_entities_filtered{type="furnace"}) do local r=e.get_recipe() or e.previous_recipe local q=e.name.." "..(r and (type(r)=="string" and r or r.name and (type(r.name)=="string" and r.name or r.name.name)) or "-").." "..n[e.status] t[q]=(t[q] or 0)+1 end
for k,v in pairs(t) do rcon.print(k.." "..v) end

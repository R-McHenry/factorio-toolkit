-- where the logistic robots of the network go: item, from, to
local s=game.surfaces[1] local g={} local n=0
for _,r in pairs(s.find_entities_filtered{name='logistic-robot'}) do
  n=n+1
  for i,o in pairs(r.robot_order_queue or {}) do
    if i==1 then
      local tn={} for k,v in pairs(defines.robot_order_type) do tn[v]=k end
      local t=o.target; local h=r.get_inventory(defines.inventory.robot_cargo)[1]
      local k=tn[o.type]..' '..((o.target_item and o.target_item.name and (o.target_item.name.name or o.target_item.name)) or (h.valid_for_read and h.name) or '?')..' '..(t and (t.name..'@'..math.floor(t.position.x)..','..math.floor(t.position.y)) or '-')
      g[k]=(g[k] or 0)+1
    end
  end
end
local t={} for k,v in pairs(g) do t[#t+1]={v,k} end table.sort(t,function(a,b) return a[1]>b[1] end)
rcon.print('flying '..n) for i=1,math.min(#t,25) do rcon.print(t[i][1]..' '..t[i][2]) end

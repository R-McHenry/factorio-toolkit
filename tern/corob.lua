-- corob.lua: what the construction robots are at
local s=game.surfaces[1] local t={}
for _,r in pairs(s.find_entities_filtered{type='construction-robot'}) do
  local q=r.robot_order_queue[1] local k='none'
  if q then k=q.type for n,v in pairs(defines.robot_order_type) do if v==q.type then k=n end end
    if q.target_item then local nm=q.target_item.name k=k..' '..(type(nm)=='userdata' and nm.name or tostring(nm)) end
    if q.target then k=k..' @'..(q.target.valid and (q.target.name..(q.target.type=='entity-ghost' and ':'..q.target.ghost_name or '')) or '') end end
  t[k]=(t[k] or 0)+1 end
local o={} for k,v in pairs(t) do o[#o+1]=v..' '..k end table.sort(o,function(a,b) return tonumber(a:match('%d+'))>tonumber(b:match('%d+')) end)
rcon.print(string.format('%.1f ',game.tick/3600)..table.concat(o,'; '))

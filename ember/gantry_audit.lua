local s=game.surfaces.nauvis
local a={}
for _,e in pairs(s.find_entities_filtered{force='player',area={{80,-68},{310,210}}}) do
 local x,y=math.floor(e.position.x),math.floor(e.position.y)
 local k=e.name
 if e.type=='furnace' then k='stack'..math.floor((x-82)/15)..(y>100 and 'cu' or 'fe') elseif e.type=='assembling-machine' then k=e.get_recipe().name elseif e.type=='entity-ghost' then k='owe '..e.ghost_name end
 a[k]=a[k] or {0,0,0};local b=a[k];b[1]=b[1]+1
 if e.type=='furnace' or e.type=='assembling-machine' then b[2]=b[2]+e.products_finished end
 if e.status==defines.entity_status.working then b[3]=b[3]+1 end
 if e.type=='logistic-container' then a[x..','..y]=e.get_inventory(defines.inventory.chest).get_contents() end
end
rcon.print(helpers.table_to_json(a))
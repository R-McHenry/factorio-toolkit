-- the oil: wells with their yield, refineries and chemical plants with what they do, tanks with what they hold
local s=game.surfaces[1] local t={}
for _,e in pairs(s.find_entities_filtered{name='pumpjack',force='player'}) do local r=s.find_entities_filtered{type='resource',position=e.position,radius=1}[1] rcon.print('well '..math.floor(e.position.x)..','..math.floor(e.position.y)..' '..(r and math.floor(r.amount/3000)..'%' or '-')..' '..tostring(e.status)) end
local n={} for k,v in pairs(defines.entity_status) do n[v]=k end
for _,e in pairs(s.find_entities_filtered{name={'oil-refinery','chemical-plant'},force='player'}) do local r=e.get_recipe() local f='' for k,v in pairs(e.get_fluid_contents()) do f=f..' '..k..math.floor(v) end rcon.print(e.name..' '..math.floor(e.position.x)..','..math.floor(e.position.y)..' '..(r and r.name or '-')..' '..(n[e.status] or '?')..f) end
for _,e in pairs(s.find_entities_filtered{name={'storage-tank'},force='player'}) do local f='' for k,v in pairs(e.get_fluid_contents()) do f=f..' '..k..math.floor(v) end rcon.print('tank '..math.floor(e.position.x)..','..math.floor(e.position.y)..f) end

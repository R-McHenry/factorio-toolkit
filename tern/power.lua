-- what the generators make of what they could, in MW, and what each kind of machine may draw
local s=game.surfaces[1] local o={}
for _,n in pairs{'steam-turbine','steam-engine'} do local g,c,k=0,0,0 for _,e in pairs(s.find_entities_filtered{name=n}) do g=g+e.energy_generated_last_tick*60/1e6 k=k+1 end o[#o+1]=n..' x'..k..' '..string.format('%.1f',g)..' MW' end
local r={} for _,e in pairs(s.find_entities_filtered{type='reactor'}) do r[#r+1]=e.name:sub(1,4)..' '..math.floor(e.temperature)..'C fuel '..e.get_fuel_inventory().get_item_count() end
local lo,n=0,0 for _,e in pairs(s.find_entities_filtered{type={'assembling-machine','lab','mining-drill'},force='player'}) do n=n+1 if e.status==defines.entity_status.low_power then lo=lo+1 end end
rcon.print(table.concat(o,' | ')..' | '..table.concat(r,' ')..' | machines '..n..' low '..lo..' | cells '..(game.forces.player.get_item_production_statistics(s).get_input_count('uranium-fuel-cell')))

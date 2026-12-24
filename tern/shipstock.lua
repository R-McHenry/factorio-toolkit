-- bench only: the hub holds what the ship is made of
local s=game.surfaces['platform-1'] local h=s.find_entities_filtered{name='space-platform-hub'}[1] local inv=h.get_inventory(defines.inventory.hub_main)
local want={['asteroid-collector']=2,['chemical-plant']=4,crusher=3,['gun-turret']=12,inserter=30,['long-handed-inserter']=3,['medium-electric-pole']=16,pipe=30,['solar-panel']=10,thruster=2,['transport-belt']=80,['underground-belt']=4,['space-platform-foundation']=400,['firearm-magazine']=300}
local left={} for k,n in pairs(want) do local m=inv.insert{name=k,count=n} if m<n then left[#left+1]=k..' '..(n-m) end end rcon.print('left out: '..table.concat(left,' ')..' slots '..#inv)

-- the heavy oil's tank and its cracker
local s=game.surfaces[1] local N={} for k,v in pairs(defines.entity_status) do N[v]=k end
local t=s.find_entity('storage-tank',{124.5,66.5}) local h=s.find_entity('chemical-plant',{117.5,66.5}) local l=s.find_entity('chemical-plant',{97.5,48.5})
rcon.print('tank '..(t and math.floor((t.get_fluid_contents()['heavy-oil'] or 0)) or 'none')..' cracker '..N[h.status]..' made '..h.products_finished..' lube '..N[l.status]..' made '..l.products_finished)

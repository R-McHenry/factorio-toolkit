local s=game.surfaces[1] local st={} for k,v in pairs(defines.entity_status) do st[v]=k end
local function row(area,q) local c={} for _,e in pairs(s.find_entities_filtered{area=area,type=q}) do local k=st[e.status] c[k]=(c[k] or 0)+1 end return serpent.line(c) end
rcon.print('steel furnaces '..row({{34,72},{50,96}},'furnace'))
rcon.print('jacks far '..row({{160,225},{200,250}},'mining-drill')..' near '..row({{0,-20},{25,-5}},'mining-drill'))
for _,e in pairs(s.find_entities_filtered{area={{160,225},{200,250}},type='mining-drill'}) do rcon.print(e.position.x..','..e.position.y..' '..serpent.line(e.get_fluid_contents())..' '..st[e.status]) end
for _,p in pairs{{105,-24},{127,-24},{127,-1},{127,31},{127,49},{125,49},{126,49},{128,49},{100,47}} do local e=s.find_entities_filtered{area={{p[1],p[2]},{p[1]+1,p[2]+1}},type={'pipe','pipe-to-ground'}}[1] rcon.print(p[1]..','..p[2]..' '..(e and serpent.line(e.get_fluid_contents()) or 'none')) end

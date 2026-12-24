from g import lua
import collections
o = lua('''local s for n,x in pairs(game.surfaces) do if n:sub(1,1)=="c" and tonumber(n:sub(2)) then s=x end end local o={}
for _,b in pairs(s.find_entities_filtered{name="beacon"}) do local X=math.floor((b.position.x+450)/45+0.5)*45-450 local Y=math.floor((b.position.y+450)/45+0.5)*45-450
 local e=s.find_entities_filtered{area={{X-3,Y-3},{X+3,Y+3}},type={"assembling-machine","furnace","rocket-silo"}}[1] local w,h=e.tile_width,e.tile_height
 local gx=math.max(math.abs(b.position.x-e.position.x)-w/2-1.5,0) local gy=math.max(math.abs(b.position.y-e.position.y)-h/2-1.5,0) local on=0 for _,r in pairs(b.get_beacon_effect_receivers()) do if r==e then on=1 end end
 o[#o+1]=e.name.."|"..gx.."|"..gy.."|"..on.."|"..#b.get_module_inventory().get_contents().."|"..b.status end
for _,g in pairs(s.find_entities_filtered{type={"entity-ghost"}}) do o[#o+1]="ghost" end rcon.print(table.concat(o,"\\n"))''')
C = collections.Counter(); 
for l in o.split('\n'):
    p = l.split('|'); C[p[3], 'gap', max(float(p[1]), float(p[2])), 'filled' if p[4] != '0' else 'empty', p[5]] += 1
for k, v in sorted(C.items()): print(k, v)
print(lua('local o={} for k,v in pairs(defines.entity_status) do o[#o+1]=k.."="..v end rcon.print(table.concat(o," "))')[:900])

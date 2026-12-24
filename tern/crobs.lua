-- construction robots in the air: count by 100-tile square, with what they carry and their charge
local s=game.surfaces[1] local o,q={}, {} local n=0
for _,r in pairs(s.find_entities_filtered{type='construction-robot'}) do n=n+1 local k=math.floor(r.position.x/100)*100 ..','..math.floor(r.position.y/100)*100 local c=r.get_inventory(defines.inventory.robot_cargo) local st=c and c[1].valid_for_read and c[1].name or '-' k=k..' '..st..' e'..math.floor(r.energy/r.prototype.get_max_energy()*3) o[k]=(o[k] or 0)+1 end
rcon.print('robots '..n) for k,v in pairs(o) do rcon.print(k..' x'..v) end

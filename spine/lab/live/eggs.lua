local s=game.surfaces.gleba
rcon.print(string.format("%.2f h",game.tick/216000))
for _,e in pairs(s.find_entities_filtered{name="spidertron"}) do local o={} for _,k in pairs{"spider_ammo","spider_trunk"} do local v=e.get_inventory(defines.inventory[k]) if v then for _,c in pairs(v.get_contents()) do o[#o+1]=c.name.."="..c.count end end end rcon.print("spider hp "..e.health.." "..table.concat(o," "):sub(1,300)) end
local o={}
for _,e in pairs(s.find_entities_filtered{force="player"}) do if e.type~="character" and e.get_item_count then local ok,n=pcall(function() return e.get_item_count("pentapod-egg") end) if ok and n>0 then local r="" if e.type=="assembling-machine" then local q=e.get_recipe() r=q and q.name or "" end o[#o+1]=e.name..(r~="" and ":"..r or "").."@"..math.floor(e.position.x)..","..math.floor(e.position.y).."="..n end end end
rcon.print("eggs "..table.concat(o,"; "):sub(1,900))
local u={} for _,e in pairs(s.find_entities_filtered{force="enemy",area={{-160,-360},{0,-200}}}) do local k=e.name u[k]=(u[k] or 0)+1 end rcon.print("near "..serpent.line(u))
local st=game.forces.player.get_kill_count_statistics("gleba") local l={} for k,v in pairs(st.output_counts) do l[#l+1]=k.."="..v end rcon.print("lost "..table.concat(l," "))
rcon.print("turrets "..#s.find_entities_filtered{force="player",type={"ammo-turret","electric-turret","fluid-turret"}})

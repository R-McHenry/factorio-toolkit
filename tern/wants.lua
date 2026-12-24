-- wants.lua ITEM: who holds or asks for the item: ghosts under way, proxies, chests, machines (by kind, first place)
local it=ARGS.words[1] local s=game.surfaces.nauvis local f=game.forces.player local o={}
local function add(k,n,p) o[k]=o[k] or {0,0,p} o[k][1]=o[k][1]+n o[k][2]=o[k][2]+1 end
for _,e in pairs(s.find_entities_filtered{force=f}) do
 if e.type=='item-request-proxy' then for _,r in pairs(e.item_requests) do if r.name==it then add('proxy on '..(e.proxy_target and e.proxy_target.name or '?'),r.count,e.position) end end
 elseif e.type=='logistic-container' or e.type=='container' then local n=e.get_item_count(it) if n>0 then add('in '..e.name,n,e.position) end
 elseif e.type=='assembling-machine' or e.type=='rocket-silo' then local n=e.get_item_count(it) if n>0 then add('in '..e.name..(e.get_recipe() and ' '..e.get_recipe().name or ''),n,e.position) end
 elseif e.type:find('robot') then local n=e.get_item_count(it) if n>0 then add('carried by '..e.name,n,e.position) end
 elseif e.type=='spider-vehicle' then local n=e.get_item_count(it) if n>0 then add('spider',n,e.position) end end end
for k,v in pairs(o) do rcon.print(k..': '..v[1]..' in '..v[2]..' first '..math.floor(v[3].x)..','..math.floor(v[3].y)) end
rcon.print('total made '..f.get_item_production_statistics(s).get_input_count(it)..' used '..f.get_item_production_statistics(s).get_output_count(it))

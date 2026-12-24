-- the spider's own targeting switched on (its panel's button), and (BENCH) N rockets in its launchers
local e for _,s in pairs(game.surfaces) do for _,v in pairs(s.find_entities_filtered{name='spidertron'}) do e=v end end
e.vehicle_automatic_targeting_parameters={auto_target_without_gunner=true,auto_target_with_gunner=true}
local n=tonumber(ARGS.words[1] or 0) if n>0 then local i=e.get_inventory(defines.inventory.spider_ammo) local left=n for k=1,#i do local m=math.min(left,50) if m>0 then i[k].set_stack{name='rocket',count=m} left=left-m end end end
rcon.print('armed '..e.get_inventory(defines.inventory.spider_ammo).get_item_count('rocket'))

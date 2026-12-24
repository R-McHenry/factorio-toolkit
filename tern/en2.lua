local s=game.surfaces[1] local sp=s.find_entities_filtered{name='spidertron'}[1] local g=sp.grid local t,m=0,0 for _,e in pairs(g.equipment) do if e.name=='personal-roboport-equipment' then t=t+e.energy m=m+e.max_energy end end
local i=sp.get_inventory(defines.inventory.spider_trunk)
rcon.print('S '..math.floor(game.tick/60)-4820 ..'s at '..math.floor(sp.position.x)..','..math.floor(sp.position.y)..' ghosts '..s.count_entities_filtered{type='entity-ghost'}..' home '..i.get_item_count('construction-robot')..' ports '..math.floor(t/1e6)..'/'..math.floor(m/1e6)..' MJ')

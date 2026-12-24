local s=game.surfaces[ARGS.words[1] or 'platform-1'] local h=s.find_entities_filtered{name='space-platform-hub'}[1]
local inv={} for k,v in pairs(defines.entity_status) do inv[v]=k end
local c={} for _,i in pairs(h.get_inventory(defines.inventory.hub_main).get_contents()) do c[#c+1]=i.name..'='..i.count end rcon.print('hub '..table.concat(c,' '))
for _,e in pairs(s.find_entities_filtered{type={'assembling-machine','furnace','asteroid-collector','solar-panel','thruster','reactor','generator'}}) do local x='' if e.type=='assembling-machine' or e.type=='furnace' then x=' made '..e.products_finished end rcon.print(e.name..' '..e.position.x..','..e.position.y..' '..tostring(inv[e.status])..x) end
rcon.print('ghosts '..s.count_entities_filtered{type={'entity-ghost','tile-ghost'}}..' chunks near '..#s.find_asteroid_chunks_filtered{})
local st=game.forces.player.get_item_production_statistics(s) for n,v in pairs(st.input_counts) do rcon.print(n..' '..v) end
for _,e in pairs(s.find_entities_filtered{name='medium-electric-pole',limit=1}) do local f=e.electric_network_statistics local u=0 for n,v in pairs(f.input_counts) do rcon.print('use '..n..' '..math.floor(v/1e6)..'MJ') end for n,v in pairs(f.output_counts) do rcon.print('make '..n..' '..math.floor(v/1e6)..'MJ') end end

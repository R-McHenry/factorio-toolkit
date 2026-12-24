"""Does built-in productivity apply to recipes that take no productivity modules? Do drills roll quality?"""
import time
import roll; from roll import *
roll.S = S = f'x{int(time.time())}'
lua('local f=game.forces.player f.research_all_technologies() for _,q in ipairs{"uncommon","rare","epic","legendary"} do f.unlock_quality(q) end rcon.print("ok")')
print(roll.arm('mod', 30, 'electromagnetic-plant', 'legendary', 'speed-module', 'normal', [], [('advanced-circuit', 'normal'), ('electronic-circuit', 'normal')], 0))
print(roll.arm('emp', 30, 'electromagnetic-plant', 'legendary', 'electromagnetic-plant', 'normal', [], [('holmium-plate', 'normal'), ('steel-plate', 'normal'), ('processing-unit', 'normal'), ('refined-concrete', 'normal')], 0))
print(roll.arm('belt', 30, 'foundry', 'legendary', 'foundry', 'normal', [], [('iron-plate', 'normal')], 0))
drills = []
for d, slots, q in (('electric-mining-drill', 3, 'normal'), ('big-mining-drill', 4, 'normal'), ('big-mining-drill', 4, 'legendary')):
    n = f'{S}d{len(drills)}'; drills.append((n, d, slots, q))
    print(lua(f'''local s=game.create_surface("{n}",{{width=1200,height=1200}}); s.generate_with_lab_tiles=true; s.request_to_generate_chunks({{0,0}},6); s.force_generate_chunk_requests(); local bad=0
for i=0,39 do local X,Y=(i%10)*20-100.5,math.floor(i/10)*20-40.5; for x=-6,6 do for y=-6,6 do s.create_entity{{name="iron-ore",position={{X+x,Y+y}},amount=1000000}} end end
 local e=s.create_entity{{name="{d}",position={{X,Y}},force="player",quality="{q}",direction=defines.direction.north}}; for k=1,{slots} do if e.get_module_inventory().insert{{name="quality-module-3",quality="legendary",count=1}}==0 then bad=bad+1 end end
 local p=e.drop_position; local c=s.create_entity{{name="infinity-chest",position=p,force="player"}}; if c then c.remove_unfiltered_items=true else bad=bad+1 end
 s.create_entity{{name="substation",position={{X+8,Y+8}},force="player",quality="legendary"}}; local z=s.create_entity{{name="electric-energy-interface",position={{X-8,Y+8}},force="player"}}; z.electric_buffer_size=1e12; z.power_production=1e10; z.energy=1e12 end rcon.print("{n} bad "..bad)'''))
play('60s'); G = {k: lua(f'''local st=game.forces.player.get_item_production_statistics(game.surfaces["{k}"]) local o={{}} for _,n in ipairs{{"iron-ore","speed-module","advanced-circuit","electromagnetic-plant","processing-unit"}} do for _,q in ipairs{{"normal","uncommon","rare","epic","legendary"}} do local a,b=st.get_input_count{{name=n,quality=q}},st.get_output_count{{name=n,quality=q}} if a+b>0 then o[#o+1]=n.." "..q.." made "..a.." used "..b end end end rcon.print(table.concat(o,"; "))''') for k in (S + 'mod', S + 'emp', *[d[0] for d in drills])}
for k, v in G.items(): print(k, v)
print(lua('local o={} for _,n in ipairs{"electric-mining-drill","big-mining-drill"} do local p=prototypes.entity[n] for _,q in ipairs{"normal","legendary"} do o[#o+1]=n.." "..q.." speed "..tostring(p.mining_speed).." usage "..p.get_max_energy_usage(q)*60 end end o[#o+1]="mining bonus "..game.forces.player.mining_drill_productivity_bonus rcon.print(table.concat(o,"\\n"))'))
left = lua('local o={} for _,n in ipairs{' + ','.join(f'"{d[0]}"' for d in drills) + '} do local s=game.surfaces[n] local t=0 for _,e in pairs(s.find_entities_filtered{type="resource"}) do t=t+1000000-e.amount end o[#o+1]=n.." drawn "..t end rcon.print(table.concat(o,"; "))'); print(left)

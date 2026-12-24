"""What one inserter moves, chest to machine-like chest, with all research done."""
from g import lua, play
import time, json
S = f'h{int(time.time())}'; C = [(i, q, n) for i in ('fast-inserter', 'bulk-inserter', 'stack-inserter') for q in ('normal', 'legendary') for n in (1,)]
print(lua('local f=game.forces.player f.research_all_technologies() local o={} for _,n in ipairs{"fast-inserter","bulk-inserter","stack-inserter"} do local p=prototypes.entity[n] o[#o+1]=n.." turn "..p.get_inserter_rotation_speed("normal").." / "..p.get_inserter_rotation_speed("legendary") end rcon.print(table.concat(o,"; ").." | hand "..f.inserter_stack_size_bonus.." bulk "..f.bulk_inserter_capacity_bonus.." belt stack "..f.belt_stack_size_bonus)'))
for i, (a, q, _) in enumerate(C):
    lua(f'''local s=game.surfaces["{S}"] if not s then s=game.create_surface("{S}",{{width=200,height=200}}) s.generate_with_lab_tiles=true s.request_to_generate_chunks({{0,0}},3) s.force_generate_chunk_requests() end
local Y={i}*4-20+0.5 local c=s.create_entity{{name="infinity-chest",position={{0.5,Y}},force="player"}} c.set_infinity_container_filter(1,{{name="electronic-circuit",count=2000,mode="at-least",index=1}}) local v=s.create_entity{{name="infinity-chest",position={{2.5,Y}},force="player"}} v.remove_unfiltered_items=true
s.create_entity{{name="{a}",position={{1.5,Y}},direction=defines.direction.west,force="player",quality="{q}"}} s.create_entity{{name="substation",position={{6,Y+0.5}},force="player"}} local z=s.create_entity{{name="electric-energy-interface",position={{9,Y+0.5}},force="player"}} z.electric_buffer_size=1e10 z.power_production=1e9 z.energy=1e10
s.create_entity{{name="infinity-chest",position={{-10.5,Y}},force="player"}} rcon.print("ok")''')
# count picks by the hand's falls to empty
r = {}
q = f'''local s=game.surfaces["{S}"] storage=storage or {{}} local o={{}} for _,e in pairs(s.find_entities_filtered{{type="inserter"}}) do o[#o+1]=e.name.."|"..e.quality.name.."|"..e.held_stack.count.."|"..e.position.y end rcon.print(table.concat(o,"\\n"))'''
play('3s'); held = {}
lua(f'''local s=game.surfaces["{S}"] for _,v in pairs(s.find_entities_filtered{{name="infinity-chest"}}) do if v.position.x==2.5 then local p=v.position v.destroy() for _=1,1 do s.create_entity{{name="steel-chest",position=p,force="player",quality="legendary"}} end end end rcon.print("ok")''')
cnt = f'''local s=game.surfaces["{S}"] local o={{}} for _,v in pairs(s.find_entities_filtered{{name="steel-chest"}}) do o[#o+1]=v.position.y.."="..v.get_item_count("electronic-circuit") end rcon.print(game.tick.." "..table.concat(o," "))'''
a = lua(cnt); play('20s'); b = lua(cnt); pa, pb = ({float(x.split('=')[0]): int(x.split('=')[1]) for x in z.split(' ')[1:]} for z in (a, b)); dt = (int(b.split(' ')[0]) - int(a.split(' ')[0])) / 60
for i, (n, q, _) in enumerate(C): y = i * 4 - 20 + .5; r[f'{n}|{q}'] = round((pb[y] - pa[y]) / dt, 1)
print(round(dt, 1), 's', r); json.dump(r, open('hands.json', 'w'))

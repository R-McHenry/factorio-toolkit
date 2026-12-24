"""Power really drawn, and beacons without power."""
from g import lua, play
from rules import *
import time
S = f'p{int(time.time())}'
C = [('assembling-machine-3', 'normal', [('speed-module-3', 'normal')] * 4, [], 1), ('assembling-machine-3', 'legendary', [('productivity-module-3', 'legendary')] * 4, [('normal', [('speed-module-3', 'normal')] * 2)] * 3, 1), ('assembling-machine-3', 'normal', [('efficiency-module-3', 'legendary')] * 4, [], 1),
     ('assembling-machine-3', 'normal', [], [('normal', [('speed-module-3', 'normal')] * 2)] * 3, 0), ('assembling-machine-3', 'normal', [], [('legendary', [('speed-module-3', 'legendary')] * 2)] * 3, 1), ('assembling-machine-3', 'rare', [('quality-module-3', 'normal')] * 4, [('rare', [('speed-module-3', 'rare')] * 2)] * 2, 1)]
for i, (m, q, mods, bs, on) in enumerate(C):
    ms = ','.join(f'{{"{a}","{b}"}}' for a, b in mods); b0 = ','.join(f'{{{-3*k-0.0},"{bq}",{{{",".join(f"""{{"{a}","{b}"}}""" for a, b in bm)}}}}}' for k, (bq, bm) in enumerate(bs))
    lua(f'''local s=game.create_surface("{S}{i}",{{width=100,height=100}}); s.generate_with_lab_tiles=true; s.request_to_generate_chunks({{0,0}},2); s.force_generate_chunk_requests()
local e=s.create_entity{{name="{m}",position={{0.5,0.5}},force="player",quality="{q}"}}; e.set_recipe("iron-gear-wheel"); for _,x in ipairs{{{ms}}} do e.get_module_inventory().insert{{name=x[1],quality=x[2],count=1}} end
for _,b in ipairs{{{b0}}} do local z=s.create_entity{{name="beacon",position={{3.5+b[1],-2.5}},force="player",quality=b[2]}}; for _,x in ipairs(b[3]) do z.get_module_inventory().insert{{name=x[1],quality=x[2],count=1}} end end
for _,p in ipairs{{{{-1.5,-2}},{{2.5,2}}}} do end local c=s.create_entity{{name="infinity-chest",position={{-2.5,1.5}},force="player"}}; c.set_infinity_container_filter(1,{{name="iron-plate",count=800,mode="at-least",index=1}}); s.create_entity{{name="infinity-chest",position={{3.5,1.5}},force="player"}}.remove_unfiltered_items=true
s.create_entity{{name="burner-inserter",position={{-1.5,1.5}},direction=defines.direction.west,force="player",quality="legendary"}}.insert{{name="coal",count=5}}; s.create_entity{{name="burner-inserter",position={{2.5,1.5}},direction=defines.direction.west,force="player",quality="legendary"}}.insert{{name="coal",count=5}}
s.create_entity{{name="{'substation' if on else 'small-electric-pole'}",position={{{'6,6' if on else '0.5,3.5'}}},force="player",quality="{'legendary' if on else 'normal'}"}}; local z=s.create_entity{{name="electric-energy-interface",position={{{'6,9' if on else '2,4'}}},force="player"}}; z.electric_buffer_size=1e10; z.power_production=1e9; z.energy=1e10; rcon.print("ok")''')
play('20s'); q = '''local o={} for i=0,%d do local s=game.surfaces["%s"..i] local e=s.find_entities_filtered{type="assembling-machine"}[1] local n=s.find_entities_filtered{type="electric-pole"}[1].electric_network_statistics local v={} for _,k in ipairs{"%s","beacon"} do for _,ql in ipairs{"normal","uncommon","rare","epic","legendary"} do local f=n.get_flow_count{name={name=k,quality=ql},category="input",precision_index=defines.flow_precision_index.five_seconds,count=false} if f>0 then v[#v+1]=k.." "..ql.." "..f*60 end end end o[#o+1]=e.crafting_speed.."|"..e.products_finished.."|"..table.concat(v,";").."|"..e.status end rcon.print(table.concat(o,"\\n"))''' % (len(C) - 1, S, 'assembling-machine-3')
o = lua(q); print('working is 1, no power 60')
for c, l in zip(C, o.split('\n')):
    e = effects(c[0], c[2], c[3] if c[4] else []); print(c[0], c[1], c[2][:1], len(c[3]), 'beacons', c[3][:1], 'powered' if c[4] else 'BEACONS UNPOWERED', '\n   formula speed', round(speed(c[0], c[1], e), 4), 'power', round(power(c[0], c[1], e)), 'beacon power each', c[3] and round(B[c[3][0][0]]['usage']), '| game', l)

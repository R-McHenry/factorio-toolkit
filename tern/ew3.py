import json,sys
exec(open('make_plan.py').read().split("def nest(")[0].split("STACK=")[0])
b=bill('b_ew'); R=int(sys.argv[1]); P=int(sys.argv[2]); S=int(sys.argv[4])
open('fill3.lua','w').write('local e=game.surfaces[1].find_entities_filtered{name="spidertron"}[1] e.teleport({300,-60}) local i=e.get_inventory(defines.inventory.spider_trunk) i.clear() i.insert{name="construction-robot",count=%d} '%R+' '.join(f'i.insert{{name="{k}",count={v}}}' for k,v in b.items())+f' for k=1,{P} do e.grid.put{{name="personal-roboport-equipment"}} end for k=1,{S} do e.grid.put{{name="solar-panel-equipment"}} end rcon.print(i.count_empty_stacks()..serpent.line(e.grid.get_contents()))')
Q=json.load(open('out/ew.pieces.json'))
o='from bench3\n[ game --file spider.lua requests clear trash=no\n  at +1s\n  game --file fill3.lua\n'+''.join(f'  ew{i}: paste out/{n}.fkp @0,0 ghosts\n' for i,(x,y,n,c) in enumerate(Q,1))
for i,(x,y,n,c) in enumerate(Q,1): o+=f'  game --file spider.lua go {x},{y}\n  when arrived kit-spider and built ew{i}\n'
o+='  game --file nestn.lua\n]\non smp repeat 60s when time >= 1m do game --file en2.lua\nend +%sm\n'%sys.argv[3]
open('ew3.plan','w').write(o)

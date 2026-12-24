"""the station over Nauvis: everything stands round the hub and is handed in and out of it, no belts"""
import json
from tern import *
force(research="none")
L=[]; W=[]
def cc(item,op,n): return f"""circuit_enabled=true circuit_condition='{{"first_signal":{{"type":"item","name":"{item}"}},"comparator":"{op}","constant":{n}}}'"""
def filt(*items): return "use_filters=true filters='"+json.dumps([{"index":i+1,"name":n,"quality":"normal","comparator":"="} for i,n in enumerate(items)],separators=(',',':'))+"'"
def hand(x,y,d,extra='',kind='inserter'):
    L.append(f'{kind} {x},{y} {d} {extra}'.rstrip())
    if 'circuit' in extra: W.append((x,y,kind))
# crushers on the north side: chunk in while its product is short, product and spare chunk out
for a,kind,prod,n in ((-4,'metallic','iron-ore',120),(-1,'carbonic','carbon',60),(2,'oxide','ice',60)):
    L.append(f'crusher {a+1},-7 N recipe={kind}-asteroid-crushing')
    hand(a,-5,'S',cc(prod,'<',n)+' '+filt(f'{kind}-asteroid-chunk')); hand(a+1,-5,'N')
# the packs on the south side
for c in (-3,0,3):
    L.append(f'assembling-machine-2 {c},6 recipe=space-science-pack'); hand(c-1,4,'N'); hand(c,4,'S')
# the furnace west
L.append('electric-furnace -7,-2'); hand(-5,-3,'E',cc('iron-plate','<',100)+' '+filt('iron-ore')); hand(-5,-2,'W')
# collectors east, three hands each: one for each kind of chunk, while the hub has few of it
for cy in (-3,2):
    L.append(f'asteroid-collector 6,{cy} E')
    for i,k in enumerate(('metallic','carbonic','oxide')): hand(4,cy-1+i,'E',cc(f'{k}-asteroid-chunk','<',4)+' '+filt(f'{k}-asteroid-chunk'))
for x,y in ((-7,1),(-7,4),(6,-6),(6,6)): L.append(f'solar-panel {x},{y}')
for x,y in ((-2,-5),(4,-5),(-5,0),(-2,4),(4,4)): L.append(f'medium-electric-pole {x},{y}')
open('ents/orbit.ent','w').write('\n'.join(L)+'\n')
open('b_orbit.fk','w').write('# the station over Nauvis (orbit_gen.py): stands round the hub at the origin, no belts\nl = Literal<file="ents/orbit.ent"> @(0, 0)\n')
d=elaborate('b_orbit.fk'); print([ (f.code,f.msg[:120]) for f in d.findings if not f.warning][:5])
l=standing_layout(d); write_layout(l,'out/b_orbit.fkp'); print(bill(l))
open('orbit_wires.txt','w').write('\n'.join(f'  wire @0,0 space-platform-hub @{x},{y} {k} red' for x,y,k in W)+'\n')

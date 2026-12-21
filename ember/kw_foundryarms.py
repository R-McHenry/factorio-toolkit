"""A second starter arm line. Draw boards from the robot shop and iron from the twin return."""
from pathlib import Path
from collections import Counter
import json, re, sys
from fk.api import Catalog, read_layout, read_reading
from spine_build import Parts

CORE='kw_foundryarms'
FAST='kw_foundryarms_fast'
LOADER='kw_foundryarms_loader'
AM='assembling-machine-1'
ARM='inserter'
LONG='long-handed-inserter'
STORE='storage-chest'
POLE='small-electric-pole'
ORDERS="""[
  # Filter the new output arm before the frame press changes recipes.
  at 91m45s
  builderOutput: paste kw_foundryarms_loader.fkp @0,0 ghosts strict
]
[
  # Iron from the paired return and boards direct from the swarm buffer.
  at 91m20s
  foundryArms: paste kw_foundryarms.fkp @0,0 ghosts strict
]
[
  when done robotBoards and done foundryArms
  wire @-9,42 small-electric-pole @-10,45 small-electric-pole copper
]
[
  # Ship the first two dozen ordinary inserters before the fast press draws from the belt.
  when research fast-inserter and done foundryArms and finished @-8,46 >= 24
  at 97m
  foundryFast: paste kw_foundryarms_fast.fkp @0,0 ghosts strict
  wire @-10,45 small-electric-pole @-13,44 small-electric-pole copper
  when done foundryFast
  carry iron-plate 32 in @-14,46 --slot 0
  carry electronic-circuit 32 in @-14,46 --slot 1
]
on fastStock repeat 90s when built foundryFast and have fast-inserter < 12 and free electronic-circuit >= 12 and have iron-plate >= 12 do carry iron-plate 12 in @-14,46 --slot 0
on fastGreen repeat 90s when built foundryFast and have fast-inserter < 12 and free electronic-circuit >= 12 do carry electronic-circuit 12 in @-14,46 --slot 1"""

def cap(d,item,n):
    c=dict(comparator='<',constant=n,first_signal=dict(name=item,type='item'))
    return d+" connect_to_logistic_network=true logistic_condition='"+json.dumps(c,separators=(',',':'))+"'"

def build():
    p=Parts()
    p.put(AM,-8,50,'recipe=iron-gear-wheel')
    p.put(AM,-8,46,'recipe=inserter')
    p.put(ARM,-8,44,'N')
    p.put(ARM,-8,48,'S')
    for y in (46,49,50):
        p.put(LONG,-5,y,'E')
    p.put(ARM,-10,46,cap('E','inserter',120))
    # Merge both products into the board chest. Its input arm on -8,44
    # selects circuits, leaving both types of arm for the network.
    p.col(-11,44,46,'N')
    p.row(-11,-10,43)
    p.put(ARM,-9,43,'W')
    for x,y in ((-10,45),(-10,49),(-6,49)):
        p.pole(x,y)
    p.save(CORE)
    p=Parts()
    p.put(AM,-14,46,'recipe=fast-inserter')
    p.put(ARM,-12,46,cap('E','fast-inserter',24))
    p.put(ARM,-14,44,cap('S','fast-inserter',24))
    p.row(-14,-12,43)
    p.pole(-13,44)
    p.save(FAST)
    p=Parts()
    p.put(ARM,-22,3,"""N use_filters=true filters='[{"index":1,"name":"construction-robot"}]'""")
    p.save(LOADER)
    p=Parts()
    p.lines.extend(l.split(' ',2)[2] for l in Path('kw_swarm.fkp').read_text().splitlines()
                   if l.startswith('e ') and 'inserter -22,3' not in l)
    assert len(p.lines)==8
    p.save('kw_foundryarms_belt')

def check():
    cat=Catalog.load()
    d={}
    plan=Path('kilnway.plan').read_text()
    assert ORDERS in plan
    for s,a,b,t in [('base',0,0,'')]+re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',plan):
        if s.startswith('kw_foundryarms') or 'on platform' in t:continue
        l=read_reading('history90_layout.json').layout if s=='base' else read_layout(s+'.fkp')
        for e in l.entities.values():
            for x,y in l.cells(cat,e):
                d[x+int(a),y+int(b)]=e.name
    loads=set()
    for s in (CORE,FAST,LOADER,'kw_foundryarms_belt'):
        l=read_layout(s+'.fkp')
        for e in l.entities.values():
            if e.name in (AM,ARM,LONG):
                loads.add(l.xy(e))
            for q in l.cells(cat,e):
                assert q not in d,(q,d.get(q))
                d[q]=e.name
    for x,y in loads:
        assert any(max(abs(x-i),abs(y-j))<=r for(i,j),n in d.items()
                   for r in [2 if n==POLE else 3]if n in (POLE,'medium-electric-pole')),(x,y)
    for y in (46,49,50):
        assert d[-3,y]=='transport-belt' and d[-7,y]==AM
    assert d[-8,43]==STORE and d[-9,43]==ARM
    assert all(d[q]=='transport-belt' for q in
               [(-11,y)for y in range(44,47)]+[(x,43)for x in range(-14,-9)])
    assert d[-22,4]=='transport-belt' and d[-22,2]=='assembling-machine-2'
    assert [x['name']for x in cat.recipe('fast-inserter')['ingredients']]==['iron-plate','electronic-circuit',ARM]
    print('Arm and gear feeds, output arms, filtered robot loader and pole coverage checked.')

if __name__=='__main__':
    if '--build' in sys.argv:build()
    check()

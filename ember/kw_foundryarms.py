"""A second starter arm line. Draw boards from the robot shop and iron from the twin return."""
from pathlib import Path
from collections import Counter
import json, re, sys
from fk.api import Catalog, read_layout, read_reading
from spine_build import Parts

CORE='kw_foundryarms_link'
FAST='kw_foundryarms_boost'
LOADER='kw_foundryarms_loader'
AM='assembling-machine-1'
ARM='inserter'
LONG='long-handed-inserter'
STORE='storage-chest'
POLE='small-electric-pole'
ORDERS="""[
  # Iron from the paired return and boards direct from the swarm buffer.
  at 91m20s
  foundryArms: paste kw_foundryarms_link.fkp @0,0 ghosts strict
]
[
  when done robotBoards and done foundryArms
  wire @-9,42 small-electric-pole @-10,45 small-electric-pole copper
]
[
  # Ship the first two dozen ordinary inserters before the fast press draws from the belt.
  when research fast-inserter and done foundryArms and finished @-8,46 >= 24
  at 97m
  foundryFast: paste kw_foundryarms_boost.fkp @0,0 ghosts strict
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
    # Direct circuit handoff from y41 to y45. The output long arm crosses
    # it, taking both products off opposite sides of the belt at (-12,43).
    p.col(-11,44,46,'N')
    p.put('transport-belt',-11,43,'W')
    p.put('transport-belt',-12,43,'N')
    p.put(LONG,-10,43,'W')
    p.put(LONG,-9,43,'N')
    for x,y in ((-10,45),(-10,49),(-6,49)):
        p.pole(x,y)
    p.save(CORE)
    p=Parts()
    p.put(AM,-14,46,'recipe=fast-inserter')
    p.put(ARM,-12,46,cap('E','fast-inserter',24))
    p.put(ARM,-14,44,cap('S','fast-inserter',24))
    p.row(-14,-13,43)
    p.pole(-13,44)
    p.save(FAST, Path(FAST+'.fk').read_text())


def legacy_loader():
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
    facing={}
    for s in (CORE,FAST):
        l=read_layout(s+'.fkp')
        for e in l.entities.values():
            facing[l.xy(e)]=l.dir(e) or 0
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
    assert d[-8,43]==STORE and d[-9,43]==d[-10,43]==LONG
    assert facing[-9,43]==0 and d[-9,41]=='assembling-machine-2' and d[-9,45]==AM
    assert facing[-10,43]==12
    assert facing[-12,43]==0 and facing[-11,43]==12 and facing[-13,43]==4
    assert facing[-11,44]==facing[-11,45]==facing[-11,46]==0
    assert all(d[q]=='transport-belt' for q in
               [(-11,y)for y in range(44,47)]+[(x,43)for x in range(-14,-10)])
    assert d[-22,2]=='assembling-machine-2' and d[-28,-1]=='fast-inserter'
    assert [x['name']for x in cat.recipe('fast-inserter')['ingredients']]==['iron-plate','electronic-circuit',ARM]
    print('Arm and gear feeds, output arms, frame equipment and pole coverage checked.')

if __name__=='__main__':
    if '--build' in sys.argv:build()
    check()

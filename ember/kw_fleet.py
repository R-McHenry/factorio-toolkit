"""Filter the battery iron branch and make circuits near the frame shop."""
from pathlib import Path
import json
import sys
from fk.api import Catalog, read_layout
from spine_build import Parts

IRON = '''use_filters=true filters='[{"index":1,"name":"iron-plate"}]' '''.strip()
GATE = 'kw_fleet_gate'
SHOP = 'kw_fleet_local'


def build():
    p=Parts()
    p.put('inserter',0,0,'W '+IRON)
    p.save(GATE,'''gate = Literal<file="kw_fleet_gate.ent"> @(-6,-21)
''')
    p=Parts()
    # The copper lane passes directly south of both shops. Take iron
    # over the lubricant main, and go under the water pipe at x=-9.
    p.put('long-handed-inserter',14,-1,'S '+IRON)
    p.put('transport-belt',14,-3,'W')
    for a,b in ((13,8),(7,2)):
        p.put('underground-belt',a,-3,'W ug=in')
        p.put('underground-belt',b,-3,'W ug=out')
    p.put('transport-belt',1,-3,'W')
    p.put('transport-belt',0,-3,'S')
    p.put('assembling-machine-1',-4,0,'recipe=copper-cable')
    p.put('assembling-machine-1',0,0,'recipe=electronic-circuit')
    p.put('inserter',-4,2,'S')
    p.put('inserter',-2,0,'W')
    p.put('inserter',-2,1,'W')
    p.put('inserter',0,-2,'N')
    p.put('inserter',-1,-2,'S')
    p.put('storage-chest',-1,-3,'bar=1')
    for x,y in ((-3,2),(-2,-2),(1,-2),(7,-2),(13,-1)):
        p.pole(x,y)
    p.save(SHOP,'''module FleetBoards box (-5,-3) (14,2) {
  pair = Literal<file="kw_fleet_local.ent"> @(0,0)
  port copper: in copper-plate @(-4,2,s)
  port iron: in iron-plate @(14,-1,s)
}
north = FleetBoards @(-21,-31)
''')


def orders():
    return """[
  # Replace the unfiltered hand before the belt and inserter surplus
  # starts crossing the battery and sulfuric acid feed.
  at 107m
  decon -6,-21,-6,-21
  at +40s
  batteryIron: paste kw_fleet_gate.fkp @0,0 ghosts strict
]
[
  at 106m
  carry iron-plate 92 in @-1,-24
  carry iron-plate 40 in @4,-24
]
[
  when done supplyBench
  at 126m
  fleetGreens: paste kw_fleet_local.fkp @0,0 ghosts strict
  wire @-12,-30 small-electric-pole @-14,-33 small-electric-pole copper
]"""

def view(name='kw_wave187'):
    rec=Path('../.game/ember/plays',name+'.jsonl')
    with rec.open(encoding='utf8') as stream:
        for line in stream:
            if 'seen' not in line or 'read ' not in line:
                continue
            row=json.loads(line)
            if row['row']!='view':
                continue
            data={}
            for key,b in row['result']['seen'].items():
                x,y,n=key.split('/')[-1].split('#')[0].split(',')
                data[int(x),int(y)]=n,b
            if (-7,-30) in data and (-1,-24) in data:
                yield row['tick']/3600,data


def check():
    from math import dist
    cat=Catalog.load()
    g=read_layout(GATE+'.fkp')
    l=read_layout(SHOP+'.fkp')
    cells={q:(e.name,l.dir(e) or 0,dict(e.attrs)) for e in l.entities.values() for q in l.cells(cat,e)}
    e=next(iter(g.entities.values()))
    assert g.xy(e)==(-6,-21) and g.dir(e)==12
    for attrs in (dict(e.attrs),cells[-7,-32][2]):
        assert attrs['use_filters']=='true' and json.loads(attrs['filters'])==[dict(index=1,name='iron-plate')]
    assert cells[-7,-32][:2]==('long-handed-inserter',8)
    assert cells[-25,-29][:2]==('inserter',8)
    assert cells[-21,-33][:2]==('inserter',0)
    assert cells[-22,-33][:2]==('inserter',8)
    assert cells[-22,-34][0]=='storage-chest'
    for i,j in [(-8,-13),(-14,-19)]:
        assert i-j==5 and cells[i,-34][2]['ug']=='in' and cells[j,-34][2]['ug']=='out'
    poles={p for p,(n,d,a) in cells.items() if n=='small-electric-pole'}
    for e in l.entities.values():
        n,p=e.name,l.xy(e)
        if 'inserter' in n or n.startswith('assembling'):
            assert min(max(abs(x-p[0]),abs(y-p[1])) for x,y in poles)<=2,p
    assert sum(w.colour=='copper' for w in l.wires)==len(poles)-1
    assert (-14,-33) in poles and dist((-14,-33),(-12,-30))<=7.5
    checked=0
    for t,v in view():
        if t<104 or (-25,-28) not in v:continue
        for q,(n,b) in v.items():
            if not (-33<=q[0]<=0 and -40<=q[1]<=-22):continue
            for d in (0,4):
                assert not set(cat.cells(n,q,d))&cells.keys(),(t,q,n,d)
        assert v[-6,-21][0]=='inserter'
        assert v[-7,-30][0]==v[-25,-28][0]=='transport-belt'
        assert v[-5,-23][0]==v[-12,-30][0]=='small-electric-pole'
        checked+=1
    assert checked>0
    print('Filtered battery and green feeds clear in',checked,'surveys. Power and pickups checked.')


if __name__=='__main__':
    if '--build' in sys.argv:build()
    if '--plan' in sys.argv:print(orders())
    else:check()

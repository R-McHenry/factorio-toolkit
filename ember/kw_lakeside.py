"""Twin reactors by the eastern fuel works. Run with --build after edits."""
import sys,json,re
from collections import Counter,defaultdict
from pathlib import Path
from math import dist
from fk.api import Catalog,read_layout
from fk.facts.pumps import may_stand
from spine_build import Parts
from kw_rim import terrain,contains,reach

def build():
    # One independent steam path per exchanger. The centre pipe gives
    # the pole beside it access to both turbines.
    Path('kw_lakeside_pair.ent').write_text(
        'heat-exchanger 0,-4 N\nsteam-turbine 0,-8 N\npipe 0,-11\n'
        'steam-turbine 0,-14 N\nsmall-electric-pole 1,-11\n',encoding='utf8')
    p=Parts()
    for x,d in [(0,-1),(5,1)]:
        p.put('nuclear-reactor',x,0)
        p.put('steel-chest',x+d*4,0)
        p.put('inserter',x+d*3,0,'W' if d<0 else 'E')
        p.put('inserter',x+d*3,2,'E' if d<0 else 'W')
        p.put('steel-chest',x+d*4,2)
        p.pole(x+d*5,1)
    for sign in (-1,1):
        for x in range(-8,14):p.put('heat-pipe',x,3*sign)
        for x in range(15,20):p.put('pipe',x,4*sign)
        p.put('offshore-pump',20,4*sign,'E')
    for y in [-11,-5,0,5,11]:p.pole(-11,y)
    p.pole(15,-6)
    p.pole(15,1)
    unit='''module Pair box (-1,-16) (1,-4) {
  a = Literal<file="kw_lakeside_pair.ent"> @(0,0)
}
module LakeStation box (-11,-16) (20,16) {
  core = Literal<file="kw_lakeside.ent"> @(0,0)
'''
    for i in range(8):
        unit+=f'  north{i} = Pair @({3*i-8},0)\n  south{i} = Pair @({13-3*i},0,rot 2)\n'
    p.save('kw_lakeside',unit+'}\nstation = LakeStation @(462,80)\n')
    p=Parts()
    p.put('roboport',0,0)
    p.pole(-3,-4)
    p.pole(-3,2)
    p.put('assembling-machine-2',5,-5,'recipe=nuclear-reactor')
    p.put('inserter',3,-5,'E')
    p.put('storage-chest',2,-5,'bar=1')
    p.pole(3,-3)
    p.pole(1,2)
    p.save('kw_lakeside_shop','''module ReactorShop box (-3,-6) (6,2) {
  work = Literal<file="kw_lakeside_shop.ent"> @(0,0)
}
shop = ReactorShop @(451,65)
''')

    # The launch paving belt carries concrete west at y113. Leave that
    # path open and collect up to one stack beyond the parallel brick lane.
    p=Parts()
    p.put('long-handed-inserter',0,0,'N')
    p.put('storage-chest',0,2,'bar=1')
    p.pole(-1,0)
    p.save('kw_lakeside_concrete','''module PavingStock box (-1,0) (0,2) {
  tap = Literal<file="kw_lakeside_concrete.ent"> @(0,0)
}
stock = PavingStock @(279,115)
''')

PLANT="""[
  when done cellshop
  reactorTools: paste kw_lakeside_shop.fkp @0,0 ghosts strict
  wire @445,58 small-electric-pole @448,61 small-electric-pole copper
  lakeside: paste kw_lakeside.fkp @0,0 ghosts strict
  wire @452,67 small-electric-pole @451,69 small-electric-pole copper
]
[
  when done dockPaving
  lakePaving: paste kw_lakeside_concrete.fkp @0,0 ghosts strict
  wire @278,115 small-electric-pole @280,112 small-electric-pole copper
]
[
  when built reactorTools and research nuclear-power and made rocket-silo >= 1
  carry steel-plate 500 in @456,60
  carry copper-plate 500 in @456,60
  carry advanced-circuit 500 in @456,60
  carry concrete 500 in @456,60
  when made nuclear-reactor >= 1
  carry steel-plate 500 in @456,60
  carry copper-plate 500 in @456,60
  carry advanced-circuit 500 in @456,60
  carry concrete 500 in @456,60
]
on lakeWest repeat 950s when built lakeside and made uranium-fuel-cell >= 10 and have uranium-fuel-cell >= 5 do carry uranium-fuel-cell 5 in @458,80
on lakeEast repeat 950s when built lakeside and made uranium-fuel-cell >= 10 and have uranium-fuel-cell >= 5 do carry uranium-fuel-cell 5 in @471,80"""

def walk(net,q):
    seen={q}
    stack=[q]
    while stack:
        for n in net[stack.pop()]-seen:
            stack.append(n)
            seen.add(n)
    return seen

def check():
    cat=Catalog.load()
    chunks,rock,_=terrain()
    data=json.loads(Path('kw_rim_survey.json').read_text())
    water={(x,y) for a,y,b in data['water'] for x in range(a,b+1)}
    wires=defaultdict(set)
    sites={}
    poles=set()
    tiles={}
    fx={}
    names=['kw_lakeside_shop','kw_lakeside','kw_lakeside_concrete']
    for stem in names:
        l=read_layout(stem+'.fkp')
        for e in l.entities.values():
            q=l.xy(e)
            sites[q]=e.name
            if e.name=='small-electric-pole':poles.add(q)
            if e.name=='offshore-pump':assert may_stand(q,l.dir(e),water)
            for cell in l.cells(cat,e):
                assert cell not in tiles and cell not in rock and contains(*cell),cell
                assert (cell[0]//32,cell[1]//32) in chunks,cell
                tiles[cell]=q
            for box in cat.fluid_boxes(e.name,q,l.dir(e) or 0):
                for c in box.conns:fx[c.tile,c.target]=q,box.box
        for w in l.wires:
            if w.colour!='copper':continue
            a,b=l.xy(l.entities[w.a]),l.xy(l.entities[w.b])
            assert dist(a,b)<=7.5
            wires[a].add(b)
            wires[b].add(a)
    assert sites[279,115]=='long-handed-inserter' and sites[279,117]=='storage-chest'
    assert dist((278,115),(280,112))<=7.5
    poles.remove((278,115))
    # This is the one inter-stamp link on site.
    wires[452,67].add((451,69))
    wires[451,69].add((452,67))
    assert dist((445,58),(448,61))<=7.5
    assert walk(wires,(448,61))==poles,poles-walk(wires,(448,61))
    for q,n in sites.items():
        if n in {'roboport','assembling-machine-2','inserter','steam-turbine'}:
            assert any(max(abs(x-i),abs(y-j))<=2 for i,j in poles for (x,y),v in tiles.items() if v==q),(n,q)
    fluid=defaultdict(set)
    for (a,b),u in fx.items():
        if (b,a) in fx:
            v=fx[b,a]
            fluid[u].add(v)
            fluid[v].add(u)
    for sign in [1,-1]:
        y=80+4*sign
        wet=walk(fluid,((482,y),1))
        for x in range(454,476,3):
            assert ((x,y),1) in wet,(x,y,wet)
            steam=walk(fluid,((x,y),2))
            assert not wet & steam
            assert {q for q,k in steam if sites[q]=='steam-turbine'}=={(x,80+8*sign),(x,80+14*sign)},steam
            assert sites[x,80+3*sign]=='heat-pipe'
        assert all(sites[x,80+3*sign]=='heat-pipe' for x in range(454,476))
    assert sites[462,80]==sites[467,80]=='nuclear-reactor'
    assert all(reach(q,(451,65)) for q in sites if q[0]>400)
    assert reach((451,65),(423,78))
    for plan in ['kilnway.plan','kilnway-open.plan']:
        text=Path(plan).read_text()
        for stem,i,j,end in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',text):
            if stem in names or 'on platform' in end:continue
            l=read_layout(stem+'.fkp')
            for e in l.entities.values():
                for x,y in l.cells(cat,e):
                    assert (x+int(i),y+int(j)) not in tiles,(stem,x,y)
        assert PLANT.replace('done dockPaving','done plantFlight' if '-open' in plan else 'done dockPaving') in text
    print('Two separate water intakes, 16 steam circuits, both heat rails and power distribution verified.')
    print(len(sites),Counter(sites.values()))

if __name__=='__main__':
    if '--build' in sys.argv:build()
    check()

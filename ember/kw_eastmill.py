"""Two independently deployable horizontal smelters for the east.

Run python -B kw_eastmill.py in ember with PYTHONPATH=C:/fk to regenerate.
Each stamp uses the same unmodified WestMill, with its own collection belts.
"""
from collections import Counter
from pathlib import Path
from math import dist
import re
import sys
from fk.api import Catalog,read_layout
from spine_build import Parts

STEP={0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}
NORTH='kw_eastmill_north'
SOUTH='kw_eastmill_south'
ORIGIN={NORTH:(360,-112),SOUTH:(360,-87)}


def mix():
    p=Parts()
    # Two inward side loads of coal, two outward side loads of ore.
    p.row(27,31,0,'W')
    p.put('splitter',26,0,'W')
    p.col(25,-4,0,'N')
    p.col(25,1,4)
    for y in (-5,5):p.row(24,25,y,'W')
    p.put('splitter',30,-8,'S')
    p.col(30,-7,-7)
    p.row(26,30,-6,'W')
    p.col(25,-6,-6)
    p.col(31,-7,-2)
    p.under(31,-1,1)
    p.col(31,2,5)
    p.row(26,31,6,'W')
    p.col(25,6,6,'N')
    for x in (1,3,7,11,15,19,23):
        for y in (-4,-1,1,4):
            p.pole(x,y)
    Path('kw_eastmill_mix.ent').write_text('\n'.join(p.lines)+'\n',encoding='utf8')


def stamp(name,belts):
    x,y=ORIGIN[name]
    belts.save(name,f'''import WestMill from "kw_eastmill_cell.fk"
metal = WestMill<ore=copper-ore,recipe=copper-plate,product=copper-plate> @({x},{y})
approach = Literal<file="{name}.ent"> @(0,0)
''')


def build():
    mix()
    p=Parts()

    def west(x,y,n):
        for _ in range(n):
            p.put('underground-belt',x,y,'W ug=in')
            p.put('underground-belt',x-5,y,'W ug=out')
            x-=6

    p.col(393,-129,-125)
    p.put('splitter',392,-124,'S')
    p.row(392,392,-123,'W')
    p.col(391,-123,-121)
    p.row(392,399,-112,'W')
    p.row(355,359,-112,'W')
    p.col(354,-112,-112)
    for y in (-111,-105,-99):p.under(354,y,y+5)
    p.under(354,-93,-89)
    p.row(354,354,-88,'W')
    west(353,-88,2)
    # The north crossing must start at 339 to clear the diagonal cliff.
    p.row(340,341,-88,'W')
    west(339,-88,2)
    p.row(325,327,-88,'W')
    for x in (345,352,358):p.pole(x,-108)
    stamp(NORTH,p)

    p=Parts()
    p.under(393,-123,-118)
    p.col(393,-117,-114)
    p.under(393,-113,-111)
    for y in (-110,-104):p.under(393,y,y+5)
    p.row(392,393,-98,'W')
    p.col(391,-98,-96)
    p.row(392,399,-87,'W')
    # The live cliff at (338,-85.5) also blocks the old entrance at y=-87.
    # Tunnel under the full ridge from the dry tile at 339.
    west(359,-87,3)
    p.row(340,341,-87,'W')
    p.put('fast-underground-belt',339,-87,'W ug=in')
    p.put('fast-underground-belt',333,-87,'W ug=out')
    west(332,-87,1)
    p.row(325,326,-87,'W')
    p.pole(361,-102)
    p.pole(361,-96)
    stamp(SOUTH,p)


def plan():
    return '''[
  eastMillOne: paste kw_eastmill_north.fkp @0,0 ghosts strict
  wire @339,-108 small-electric-pole @345,-108 small-electric-pole copper
]
[
  when done eastMillOne
  eastMillTwo: paste kw_eastmill_south.fkp @0,0 ghosts strict
  wire @361,-108 small-electric-pole @361,-102 small-electric-pole copper
]'''


def check(terrain=None):
    cat=Catalog.load()
    occupied={}
    placements=set(re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',Path('kilnway.plan').read_text()))
    for stem,a,b in placements:
        if stem in ORIGIN:continue
        l=read_layout(stem+'.fkp')
        for e in l.entities.values():
            for i,j in l.cells(cat,e):occupied[i+int(a),j+int(b)]=stem
    cells,belts,poles,arms={},{},set(),{}
    total=Counter()
    links=[]
    for stem,(x,y) in ORIGIN.items():
        l=read_layout(stem+'.fkp')
        count=Counter(e.name for e in l.entities.values())
        print(stem,len(l.entities),count)
        assert count['steel-furnace']==24 and count['inserter']==48
        total.update(count)
        for e in l.entities.values():
            d=l.dir(e) or 0
            q=l.xy(e)
            if e.name=='inserter':arms[q]=d
            if e.name=='small-electric-pole':poles.add(q)
            for p in l.cells(cat,e):
                assert p not in occupied and p not in cells,(p,occupied.get(p),cells.get(p))
                cells[p]=e.name
                if e.name in ('transport-belt','underground-belt','fast-underground-belt','splitter'):
                    belts[p]=e.name,d,dict(e.attrs).get('ug')
        for w in l.wires:
            if w.colour=='copper':
                a,b=l.xy(l.entities[w.a]),l.xy(l.entities[w.b])
                assert dist(a,b)<=7.5,(a,b)
                links.append((a,b))
    if terrain:
        from math import floor,ceil
        import json
        a=json.loads(Path(terrain).read_text())
        cliffs={(i,j)for x,y,r,b in a['cliffs']for i in range(floor(x),ceil(r))
                for j in range(floor(y),ceil(b))}
        blocked=cliffs|set(map(tuple,a['water']))|{(338,-87)}
        assert not blocked&cells.keys(),('terrain',blocked&cells.keys())
        chunks=set(map(tuple,a['chunks']))
        assert {(x//32,y//32) for x,y in cells}<=chunks
        print('Terrain and generated chunks verified')
    def walk(q,goal):
        seen=set()
        while q!=goal:
            assert q in belts and q not in seen,(q,goal)
            seen.add(q)
            n,d,end=belts[q]
            dx,dy=STEP[d]
            if end=='in':
                reach={'underground-belt':5,'fast-underground-belt':7}[n]
                out=next(((q[0]+i*dx,q[1]+i*dy) for i in range(2,reach+1)
                          if belts.get((q[0]+i*dx,q[1]+i*dy))==(n,d,'out')),None)
                assert out,('unpaired tunnel',q)
                q=out
            else:q=q[0]+dx,q[1]+dy
        assert q in belts,q
        return seen|{q}

    for name,(x,y) in ORIGIN.items():
        walk((399,y),(x+26,y))
        for off,d in ((-5,0),(5,8)):
            mixed=walk((x+25,y+off),(x,y+off))
            walk((x+25,y+int(off>0)),(x+25,y+off))
            walk((x+30+int(off>0),y-7),(x+25,y+off))
            assert belts[x+25,y+off][1]==12
            assert belts[x+25,y+off+(1 if off>0 else -1)][1]==(d+8)%16
            assert belts[x+25,y+off-(1 if off>0 else -1)][1]==d
            for i in range(x,x+24,2):
                assert (i,y+off) in mixed
                assert arms[i,y+off*4//5]==arms[i,y+off//5]==d
                assert cells[i,y+off*3//5]==cells[i,y+off*2//5]=='steel-furnace'
        outlet=(325,-88 if name==NORTH else -87)
        walk((x+23,y),outlet)
        assert belts[outlet][1]==12
        assert belts[x+26,y][0]==belts[x+31,y-8][0]=='splitter'
    walk((393,-129),(393,-124))
    walk((392,-123),(391,-120))
    walk((393,-123),(391,-95))
    assert belts[392,-124]==belts[393,-124]==('splitter',8,None)
    links.append(((361,-108),(361,-102)))
    linked={(345,-108)}
    for _ in poles:
        for p,q in links:
            if p in linked or q in linked:linked.update([p,q])
    assert linked==poles,poles-linked
    for x,y in arms:
        assert any(max(abs(i-x),abs(j-y))<=2 for i,j in poles),(x,y)
    assert all(325<=x<=399 and -129<=y<=-78 for x,y in cells)
    assert all(-55<=x-364<55 and -55<=y+74<55 for x,y in cells)
    print('All 96 arms covered. The north mill and common fuel line run independently.')
    print('Nominal capacity 900 plates/min per row at 15 ore/s and 24 steel furnaces')
    print(total)

    from foundry_numbers import bill
    cost=bill(total)
    print('Gross plate costs',*(k+'='+str(round(cost[k],1))
          for k in ('iron-plate','copper-plate','steel-plate','stone-brick')))


if __name__=='__main__':
    if '--check' not in sys.argv: build()
    check('kw_prospect.json')
    if '--plan' in sys.argv: print(plan())

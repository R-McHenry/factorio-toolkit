"""Sixty copper and eight coal drills for the east. Run in ember.

Generate with python -B kw_basin.py. Use --check to test saved stamps,
and --plan to print the three new orders and inter-stamp power links.
"""
from collections import Counter
from math import ceil,dist,floor
from pathlib import Path
import json
import re
import sys

from fk.api import Catalog,read_layout
from spine_build import Parts
from kw_eastmill import NORTH,SOUTH,STEP

FUEL='kw_basin_coal'
TOP='kw_basin_north'
BASE='kw_basin_south'
# Number of drills on each side of the collector.
PITS={FUEL:[(395,-147,4)],TOP:[(532,-155,6),(529,-147,9)],
      BASE:[(528,-139,10),(537,-131,5)]}
LINKS={
    FUEL:[[(405,-76),*( (405,y) for y in (-82,-88,-94,-100,-106,-111,-117,-123,-125))],
          [(405,-125),(411,-125)],
          [(405,-125),(405,-131),(405,-137),(403,-143),(397,-143)],
          [(403,-143),(407,-147),(403,-151),(397,-151)]],
    TOP:[[(514,-119),(517,-125),(523,-125),(529,-127),(535,-127),(541,-127),
          (547,-127),(553,-127),(558,-127),(558,-133),(558,-139),(558,-145),
          (558,-151),(558,-155)],
         [(558,-155),(552,-159),(546,-159),(540,-159),(534,-159)],
         [(558,-151),(553,-151),(547,-151),(541,-151),(535,-151),(529,-151)],
         [(558,-145),(553,-143),(547,-143),(541,-143),(535,-143),(529,-143)]],
    BASE:[[(558,-133),(553,-135),(547,-135),(541,-135),(535,-135),(529,-135)]]}
# The first pole in each section receives power from an earlier stamp.
TIES={FUEL:[((405,-76),(405,-82))],TOP:[((514,-119),(517,-125))],
      BASE:[((558,-133),(553,-135))]}


def orders(stem):
    label={FUEL:'basinFuel',TOP:'basinNorth',BASE:'basinSouth'}[stem]
    yield '  '+label+': paste '+stem+'.fkp @0,0 ghosts strict'
    for a,b in TIES[stem]:
        yield '  wire @%d,%d small-electric-pole @%d,%d small-electric-pole copper'%(*a,*b)


def plan():
    return '\n'.join(['[',*orders(FUEL),']','[',*orders(TOP),']','[',
                      '  when done basinNorth',*orders(BASE),']'])


def trunk(p,x,y,d,length):
    dx,dy=STEP['NESW'.index(d)*4]
    while length>=6:
        p.put('underground-belt',x,y,d+' ug=in')
        p.put('underground-belt',x+5*dx,y+5*dy,d+' ug=out')
        x+=6*dx
        y+=6*dy
        length-=6
    for k in range(length):
        p.put('transport-belt',x+k*dx,y+k*dy,d)


# The 2h15 field order met a spitter spawner centred at 461.5,-99.5.
# Leave all 25 cells free. Both ore lanes clear the footprint even if the
# mining order arrives before the land mines.
GUARD = 'kw_basin_guard'
COLONY = (461,-100)
EXCLUDE = {(x,y) for x in range(459,464) for y in range(-102,-97)}


def targets():
    # The new lane positions and the two vertical iron belts bound the attack.
    choices = ((x,y) for x in range(456,467) for y in range(-102,-94)
               if (x,y) not in EXCLUDE)
    return sorted(choices,key=lambda q:(dist(q,COLONY),q))[:50]


def attack():
    p=Parts()
    for x,y in targets():p.put('land-mine',x,y)
    p.save(GUARD)


def build():
    attack()
    for stem,rows in PITS.items():
        p=Parts()
        for x,y in sorted({q for line in LINKS[stem] for q in line[1:]}):
            p.pole(x,y)
        for i,(x,y,n) in enumerate(rows):
            for a in range(x,x+3*n,3):
                p.put('electric-mining-drill',a,y-2,'S')
                p.put('electric-mining-drill',a,y+2,'N')
            bend={FUEL:393,TOP:523,BASE:524}[stem]
            p.row(bend+1,x+3*(n-1),y,'W')
            if stem==FUEL:
                p.col(393,-147,-147)
                trunk(p,393,-146,'S',17)
            elif i==0:
                p.col(bend,y,y+6)
                p.row(bend,bend,y+7,'W')
            else:
                p.row(bend,bend,y,'W')
                p.put('splitter',bend-1,y-1,'W')
                drop=501 if stem==TOP else 502
                lane=-104 if stem==TOP else -103
                end=-112 if stem==TOP else -87
                trunk(p,bend-2,y,'W',bend-2-drop)
                p.col(drop,y,y)
                trunk(p,drop,y+1,'S',lane-y-1)
                p.row(drop,drop,lane,'W')
                trunk(p,drop-1,lane,'W',drop-415)
                p.col(414,lane,lane,'N' if end<lane else 'S')
                trunk(p,414,lane+(-1 if end<lane else 1),
                      'N' if end<lane else 'S',abs(end-lane)-1)
                p.row(414,414,end,'W')
                trunk(p,413,end,'W',14)
        box,port={FUEL:('(393,-151) (411,-82)','coal @(393,-130,s)'),
                  TOP:('(400,-159) (558,-104)','copper-ore @(400,-112,w)'),
                  BASE:('(400,-142) (558,-87)','copper-ore @(400,-87,w)')}[stem]
        p.save(stem,f'''module Pit box {box} {{
  mine = Literal<file="{stem}.ent"> @(0,0)
  port ore: out {port}
}}
site = Pit @(0,0)
''')


def check():
    cat=Catalog.load()
    survey=json.loads(Path('kw_prospect.json').read_text())
    wet=set(map(tuple,survey['water']))
    for x,y,r,b in survey['cliffs']:
        wet|={(i,j) for i in range(floor(x),ceil(r)) for j in range(floor(y),ceil(b))}
    chunks=set(map(tuple,survey['chunks']))
    deposits={(x,y):(k,n) for x,y,k,n in survey['ore']}
    occupied={}
    belts={}
    ports=[(318,-70),(364,-75),(414,-125),(464,-84),(514,-125)]
    for (x,y),(i,j) in zip(ports,ports[1:]):
        assert max(abs(x-i),abs(y-j))<=50
    for x,y in ports:
        for i in range(x-2,x+2):
            for j in range(y-2,y+2): occupied[i,j]='relay'
    placements=set(re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',Path('kilnway.plan').read_text()))
    placements|={(NORTH,'0','0'),(SOUTH,'0','0')}
    for stem,a,b in placements:
        if stem in PITS or stem==GUARD:continue
        l=read_layout(stem+'.fkp')
        for e in l.entities.values():
            for i,j in l.cells(cat,e):
                q=i+int(a),j+int(b)
                occupied[q]=stem
                if stem in (NORTH,SOUTH):belts[q]=e.name,l.dir(e) or 0
    guard=read_layout(GUARD+'.fkp')
    assert len(guard.entities)==50
    assert {guard.xy(e) for e in guard.entities.values() if e.name=='land-mine'}==set(targets())
    for q in targets():
        assert q not in occupied and q not in wet and q not in EXCLUDE, (q,occupied.get(q))
        assert max(abs(q[0]-464),abs(q[1]+84))<=54 and dist(q,COLONY)<7
        occupied[q]=GUARD
    print('Crossing clear of the spawner. All 50 attack sites within seven tiles and in range of frontGap.')
    served=set()
    all_copper=set()
    total=Counter()
    for stem in PITS:
        l=read_layout(stem+'.fkp')
        drills={}
        poles=set()
        ore='coal' if stem==FUEL else 'copper-ore'
        covered=set()
        amounts=[]
        for e in l.entities.values():
            x,y=l.xy(e)
            total[e.name]+=1
            if e.name=='electric-mining-drill':
                assert (l.dir(e) or 0) in (0,8)
                drills[x,y]=l.dir(e) or 0
                deposit={(i,j) for i in range(x-2,x+3) for j in range(y-2,y+3)
                         if deposits.get((i,j),(None,))[0]==ore}
                amounts.append(sum(deposits[q][1] for q in deposit))
                covered|=deposit
            if e.name=='small-electric-pole':poles.add((x,y))
            for p in l.cells(cat,e):
                assert p not in occupied and p not in EXCLUDE,(stem,p,occupied.get(p))
                assert p not in wet and (p[0]//32,p[1]//32) in chunks,(stem,p)
                assert any(max(abs(p[0]-i),abs(p[1]-j))<=54 for i,j in ports),('reach',p)
                occupied[p]=stem
                if e.name in ('splitter','transport-belt','underground-belt'):
                    belts[p]=(e.name,l.dir(e) or 0,dict(e.attrs).get('ug'))
        if ore=='copper-ore':all_copper|=covered
        assert min(amounts)>3000
        links=[(l.xy(l.entities[w.a]),l.xy(l.entities[w.b])) for w in l.wires
               if w.colour=='copper']+TIES[stem]
        served|={(405,-76),(514,-119)}
        for _ in poles:
            for p,q in links:
                assert dist(p,q)<=7.5
                if p in served or q in served:served.update((p,q))
        assert poles<=served,poles-served
        for x,y in drills:
            assert any(max(abs(x-i),abs(y-j))<=3 for i,j in served),('power',x,y)
        outlet={FUEL:(393,-129),TOP:(399,-112),BASE:(399,-87)}[stem]
        assert belts[outlet]==('transport-belt',8 if stem==FUEL else 12)
        for (x,y),d in drills.items():
            q=x,y+2*STEP[d][1]
            seen=set()
            while q!=outlet:
                assert q in belts and q not in seen,(q,outlet)
                seen.add(q)
                n,d,end=belts[q]
                if n=='splitter':
                    assert d==12
                    q=(521,-147) if stem==TOP else (522,-131)
                    continue
                dx,dy=STEP[d]
                if end=='in':
                    end=next(((q[0]+k*dx,q[1]+k*dy) for k in range(2,6)
                              if belts.get((q[0]+k*dx,q[1]+k*dy))==(n,d,'out')),None)
                    assert end,('missing tunnel',q)
                    q=end
                else:q=q[0]+dx,q[1]+dy
        lanes=Counter(drills.values())
        expected=4 if stem==FUEL else 15
        assert lanes=={0:expected,8:expected}
        print(stem,len(l.entities),'placements,',expected,'drills/lane,',
              sum(deposits[p][1] for p in covered),ore,'minimum per drill',min(amounts))
    assert (411,-125) in served and (517,-125) in served
    print('Total unique copper',sum(deposits[p][1] for p in all_copper),'on',len(all_copper),'tiles')
    print('Equipment',total)
    from foundry_numbers import bill
    cost=bill(total)
    print('Gross plate costs',*(k+'='+str(round(cost[k],1)) for k in ('iron-plate','copper-plate')))


if __name__=='__main__':
    if '--check' not in sys.argv:build()
    check()
    if '--plan' in sys.argv:print(plan())

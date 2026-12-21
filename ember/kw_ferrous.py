"""Three identical 20-drill rows supply two full belts west to the iron works.

Use python -B kw_ferrous.py --plan in ember (PYTHONPATH=C:/fk).
Use --check to validate existing FK stamps without regenerating.
"""
import json
import re
import sys
from math import dist
from collections import Counter
from pathlib import Path
from fk.api import Catalog,read_layout
from spine_build import Parts
from kw_frontier_east import terrain
from kw_eastmill import STEP

PORT='kw_ferrous_port'
GRID='kw_ferrous_grid'
TOP='kw_ferrous_north'
MID='kw_ferrous_centre'
LOW='kw_ferrous_south'
ROWS={TOP:-85,MID:-77,LOW:-69}
POST=(514,-75)
OUTPUTS=((500,-85),(500,-65))
TIES={PORT:((507,-94),(511,-88)),GRID:((511,-81),(518,-81))}


def plan():
    return '''[
  when done frontPit
  ferrousPort: paste kw_ferrous_port.fkp @0,0 ghosts strict
  wire @507,-94 small-electric-pole @511,-88 small-electric-pole copper
]
[
  when done ferrousPort
  ferrousGrid: paste kw_ferrous_grid.fkp @0,0 ghosts strict
  wire @511,-81 small-electric-pole @518,-81 small-electric-pole copper
]
[
  when done ferrousPort
  ferrousNorth: paste kw_ferrous_north.fkp @0,0 ghosts strict
]
[
  when done ferrousPort
  ferrousCentre: paste kw_ferrous_centre.fkp @0,0 ghosts strict
]
[
  when done ferrousPort
  ferrousSouth: paste kw_ferrous_south.fkp @0,0 ghosts strict
]'''


def build():
    # The first port must fit in the existing construction square at (464,-84).
    p=Parts()
    for y in (-88,-81,-75):p.pole(511,y)
    p.put('roboport',*POST)
    p.save(PORT)
    p=Parts()
    for x in (518,525):p.pole(x,-81)
    for y in (-89,-81,-73,-65):
        for x in range(531,556,6):p.pole(x,y)
    for y in ROWS.values():p.pole(558,y)
    p.save(GRID)

    p=Parts()
    for x in range(0,30,3):
        p.put('electric-mining-drill',x,-2,'S')
        p.put('electric-mining-drill',x,2,'N')
    p.row(-1,27,0,'W')
    Path('kw_ferrous_row.ent').write_text('\n'.join(p.lines)+'\n',encoding='utf8')
    for stem,y in ROWS.items():
        p=Parts()
        if stem==MID:
            # 600/min split 300+300 between two straight-through collectors.
            p.row(526,527,y,'W')
            p.put('splitter',525,y-1,'W')
            p.col(524,-83,-78,'N')
            p.row(523,524,-84,'W')
            p.col(524,-77,-71)
            p.row(523,524,-70,'W')
        else:
            p.row(523,527,y,'W')
            p.put('splitter',522,y if stem==TOP else y-1,'W')
            if stem==TOP:p.row(500,521,y,'W')
            else:
                p.row(520,521,y,'W')
                p.col(519,y,-66)
                p.row(501,519,-65,'W')
                p.col(500,-65,-65,'N')
        p.save(stem,f'''import DrillRow from "kw_ferrous_row.fk"
field = DrillRow<ore=iron-ore> @(529,{y})
lines = Literal<file="{stem}.ent"> @(0,0)
''')


def check():
    cat=Catalog.load()
    blocked,chunks,_=terrain()
    survey=json.loads(Path('kw_prospect.json').read_text())
    iron={(x,y):n for x,y,k,n in survey['ore'] if k=='iron-ore'}
    occupied={}
    plantext=Path('kilnway.plan').read_text()
    placements=set(re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',plantext))
    for stem,a,b in placements:
        if stem.startswith('kw_ferrous_'):continue
        l=read_layout(stem+'.fkp')
        for e in l.entities.values():
            for i,j in l.cells(cat,e):occupied[i+int(a),j+int(b)]=stem
    root=TIES[PORT][0]
    assert occupied[root]=='kw_frontier_pit'
    assert occupied[464,-84]=='kw_frontier_gap'
    assert max(abs(i-j) for i,j in zip(POST,(464,-84)))<=50
    total=Counter()
    served={root}
    wires=list(TIES.values())
    poles=set()
    drills={}
    belts={}
    covered=set()
    for stem in (PORT,GRID,*ROWS):
        l=read_layout(stem+'.fkp')
        centre=(464,-84) if stem==PORT else POST
        for e in l.entities.values():
            x,y=l.xy(e)
            d=l.dir(e) or 0
            total[e.name]+=1
            if e.name=='small-electric-pole':poles.add((x,y))
            if e.name=='roboport':assert (x,y)==POST
            if e.name=='electric-mining-drill':
                assert d in (0,8)
                drills[x,y]=d
                amount={(i,j) for i in range(x-2,x+3) for j in range(y-2,y+3)
                        if (i,j) in iron}
                assert sum(iron[q] for q in amount)>15000,(x,y)
                covered|=amount
            for q in l.cells(cat,e):
                assert q not in occupied,(q,stem,occupied.get(q))
                assert q[0]>=500 and q[1]>=-95
                assert q not in blocked and (q[0]//32,q[1]//32) in chunks,q
                assert max(abs(i-j) for i,j in zip(q,centre))<=54
                occupied[q]=stem
                if e.name in ('splitter','transport-belt'):belts[q]=(e.name,d)
        wires.extend((l.xy(l.entities[w.a]),l.xy(l.entities[w.b]))
                     for w in l.wires if w.colour=='copper')
    for _ in wires:
        for a,b in wires:
            assert dist(a,b)<=7.5
            if a in served or b in served:served.update((a,b))
    assert poles<=served,poles-served
    for q in (*drills,POST):
        assert any(max(abs(x-i),abs(y-j))<=3 for x,y in [q] for i,j in served),q
    assert total['electric-mining-drill']==60
    assert total['roboport']==1

    # Trace each lane separately. Splitters maintain the side of the belt.
    # An unconnected splitter outlet sends everything to its live neighbour.
    rates=Counter()
    unused=set(belts)
    exits={525:((-78,-77),(-78,-77)),522:((-85,-84),(-85,))}
    def follow(q,side,rate,seen):
        assert q in belts and q not in seen,(q,seen)
        unused.discard(q)
        kind,d=belts[q]
        x,y=q
        if q in OUTPUTS:
            assert d==(12 if q==OUTPUTS[0] else 0)
            rates[q,side]+=rate
            return
        if kind=='splitter':
            assert d==12
            entries,ends=exits[x] if y<=-77 else ((-70,-69),(-69,))
            assert y in entries
            for j in entries:
                assert belts[x,j]==('splitter',12)
                unused.discard((x,j))
                assert ((x-1,j) in belts)==(j in ends)
            for j in ends:follow((x-1,j),side,rate/len(ends),seen|{q})
        else:
            dx,dy=STEP[d]
            t=x+dx,y+dy
            assert belts.get(t,(None,None))[1]!=(d+8)%16
            follow(t,side,rate,seen|{q})
    for (x,y),d in drills.items():
        follow((x,y+STEP[d][1]*2),d,30,set())
    assert not unused,unused
    assert rates=={(q,d):450 for q in OUTPUTS for d in (0,8)},rates
    print('All 60 drills powered and in construction reach, unique survey ore',sum(iron[q] for q in covered))
    print('Nominal ore per minute by lane',rates)
    print('Total',total)
    for q in ((499,-85),(500,-66)):print('Receiving stamp at',q,occupied.get(q))


if __name__=='__main__':
    if '--check' not in sys.argv:build()
    check()
    if '--plan' in sys.argv:print(plan())

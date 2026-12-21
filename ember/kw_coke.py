"""The steel works' own coal belt from the eastern field.

Build in ember with python -B kw_coke.py --plan and PYTHONPATH=C:/fk.
Use --check to test the compiled stamp against the current plan.
"""
from collections import Counter
from math import dist
from pathlib import Path
import json
import re
import sys
from fk.api import Catalog,read_layout
from spine_build import Parts
from kw_frontier_east import terrain
from kw_basin import trunk
from kw_eastmill import STEP

PIT='kw_coke_pit'
ROOT=(397,-151)
TIE=(391,-151)
END=(419,-86)


def plan():
    return '''[
  when done basinFuel
  cokePit: paste kw_coke_pit.fkp @0,0 ghosts strict
  wire @397,-151 small-electric-pole @391,-151 small-electric-pole copper
]'''


def build():
    p=Parts()
    for x in range(386,399,3):
        p.put('electric-mining-drill',x,-157,'S')
        p.put('electric-mining-drill',x,-153,'N')
    p.row(386,405,-155)
    for x,y in [TIE,(385,-151),(383,-155),(385,-159),(391,-159),(397,-159)]:p.pole(x,y)
    # Cross both copper belts where their underground pairs already leave gaps.
    p.col(406,-155,-154)
    trunk(p,406,-153,'S',66)
    p.col(406,-87,-87)
    p.row(406,419,-86)
    p.save(PIT,'''module CoalField box (383,-159) (419,-86) {
  mine = Literal<file="kw_coke_pit.ent"> @(0,0)
  port fuel: out coal @(419,-86,e)
}
site = CoalField @(0,0)
''')


def check():
    blocked,chunks,_=terrain()
    cat=Catalog.load()
    coal={(x,y):n for x,y,k,n in json.loads(Path('kw_prospect.json').read_text())['ore'] if k=='coal'}
    occupied={}
    belts={}
    for stem,a,b in set(re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',Path('kilnway.plan').read_text())):
        if stem==PIT:continue
        l=read_layout(stem+'.fkp')
        for e in l.entities.values():
            for i,j in l.cells(cat,e):
                q=i+int(a),j+int(b)
                occupied[q]=stem
                if e.name=='underground-belt':belts[q]=l.dir(e) or 0,dict(e.attrs)['ug']
    assert occupied[ROOT]=='kw_basin_coal'
    assert occupied[414,-125]=='kw_frontier_fuel'
    l=read_layout(PIT+'.fkp')
    poles=set()
    drills={}
    covered=set()
    minebelts=set()
    for e in l.entities.values():
        q=x,y=l.xy(e)
        for p in l.cells(cat,e):
            assert p not in occupied,(p,occupied.get(p))
            assert p not in blocked and (p[0]//32,p[1]//32) in chunks,p
            assert max(abs(p[0]-414),abs(p[1]+125))<55
            occupied[p]=PIT
        d=l.dir(e) or 0
        if e.name=='small-electric-pole':poles.add(q)
        if e.name=='electric-mining-drill':
            drills[q]=d
            tiles={(i,j) for i in range(x-2,x+3) for j in range(y-2,y+3) if (i,j) in coal}
            assert sum(coal[t] for t in tiles)>30000,q
            covered|=tiles
        if e.name in ('transport-belt','underground-belt'):
            minebelts.add(q)
            belts[q]=d,dict(e.attrs).get('ug')
    links=[(ROOT,TIE)]+[(l.xy(l.entities[w.a]),l.xy(l.entities[w.b]))
                        for w in l.wires if w.colour=='copper']
    served={ROOT}
    for _ in links:
        for u,v in links:
            assert dist(u,v)<=7.5
            if u in served or v in served:served.update((u,v))
    assert poles<=served
    for x,y in drills:
        assert any(max(abs(i-x),abs(j-y))<=3 for i,j in served),(x,y)
    unused=minebelts.copy()
    for (x,y),d in drills.items():
        q=(x,y+STEP[d][1]*2)
        seen=set()
        while True:
            assert q in minebelts and q not in seen,q
            seen.add(q)
            unused.discard(q)
            if q==END:break
            d,end=belts[q]
            dx,dy=STEP[d]
            if end=='in':
                other=next(((q[0]+i*dx,q[1]+i*dy) for i in range(2,6)
                            if belts.get((q[0]+i*dx,q[1]+i*dy))==(d,'out')),None)
                assert other in minebelts,(q,other)
                q=other
            else:q=q[0]+dx,q[1]+dy
    assert not unused and belts[END]==(4,None)
    assert Counter(drills.values())=={0:5,8:5}
    print('Covered coal',sum(coal[q] for q in covered),'10 powered drills, 150/min per lane to',END)
    print(Counter(e.name for e in l.entities.values()),'receiver',occupied.get((420,-86)))


if __name__=='__main__':
    if '--check' not in sys.argv:build()
    check()
    if '--plan' in sys.argv:print(plan())

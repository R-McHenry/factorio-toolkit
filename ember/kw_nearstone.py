"""Two additional stone drills for the starter quarry, before western masonry.

Paste orders() once the quarry's original sites are ordered. The three
starter drills and the rest of rangequarry are split by kw_pitstart.
The lower drill feeds the original belt. The upper one
needs the three feed belts in kw_firebox_brick (68,-19 through 68,-17).
Run python -B kw_nearstone.py --plan to compile or --check to verify.
"""
import argparse
from collections import Counter
from math import dist
from pathlib import Path
import re

from fk.api import Catalog, read_layout, read_reading
from kw_masonry import terrain
from spine_build import Parts

NAME='kw_nearstone'
TIES=(((61,-3),(64,-4)), ((64,-14),(64,-17)))
DRILLS={(66,-4):4,(63,-19):0}
STEP={0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}


def orders():
    return '\n'.join([f'  nearStone: paste {NAME}.fkp @0,0 ghosts strict',
        *['  wire @%d,%d small-electric-pole @%d,%d small-electric-pole copper'%(*a,*b)
          for a,b in TIES]])


def plan():
    return '[\n  when done eastpit\n'+orders()+'\n]'


def build():
    p=Parts()
    # The lower drill can start with rangequarry alone.
    p.put('electric-mining-drill',66,-4,'E')
    p.pole(64,-4)
    p.put('electric-mining-drill',63,-19,'N')
    p.pole(64,-17)
    p.row(63,67,-21)
    p.col(68,-21,-20)
    p.save(NAME)


def check(text=None):
    from fk.planner import plan as parser
    if text is None: text=Path('kilnway.plan').read_text()
    if f'paste {NAME}.fkp' not in text:
        m=re.search(r'^.*paste (?:rangequarry|kw_pitstart_works)\.fkp [^\n]+',text,re.M)
        assert m, 'Need the original quarry'
        text=text[:m.end()]+'\n'+orders()+text[m.end():]
    assert text.count(f'paste {NAME}.fkp @0,0')==1
    for line in orders().splitlines()[1:]: assert line.strip() in text
    parsed=parser.parse(text)
    parser.check(parsed)
    parser.check_names(parsed)
    cat=Catalog.load()
    stone,blocked,_,chunks=terrain()
    # Cross-check the original resource read, especially the edge tiles.
    original={}
    for line in Path('ember2survey.txt').read_text().splitlines():
        if line.startswith('resource stone '):
            original.update({(int(x),int(y)):int(n) for x,y,n in
                             re.findall(r'(-?\d+),(-?\d+)=(\d+)',line)})
    occupied={}
    own={}
    def collect(l,stem,a,b):
        for e in l.entities.values():
            pos=tuple(i+j for i,j in zip(l.xy(e),(a,b)))
            foot={(x+a,y+b) for x,y in l.cells(cat,e)}
            for q in foot:
                occupied[q]=stem,e.name,l.dir(e) or 0
            if stem==NAME: own[pos]=(e.name,l.dir(e) or 0,foot)
    collect(read_reading('history90_layout.json').layout,'starter',0,0)
    for stem,a,b in set(re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',text)):
        if stem!=NAME: collect(read_layout(stem+'.fkp'),stem,int(a),int(b))
    layout=read_layout(NAME+'.fkp')
    reachable=cat.entity('roboport')['construction_radius']
    assert occupied[54,0][1]=='roboport'
    cells=set()
    for e in layout.entities.values():
        for x,y in layout.cells(cat,e):
            q=x,y
            assert q not in cells and q not in occupied,(q,occupied.get(q))
            assert q not in blocked and (x//32,y//32) in chunks,('terrain',q)
            assert -reachable<=x-54<reachable and -reachable<=y<reachable
            cells.add(q)
    collect(layout,NAME,0,0)
    assert Counter(e.name for e in layout.entities.values())=={
        'electric-mining-drill':2, 'small-electric-pole':2,'transport-belt':7}
    assert {q:d for q,(name,d,_) in own.items() if name=='electric-mining-drill'}==DRILLS
    power=set()
    for a,b in TIES:
        assert occupied[a][1]==occupied[b][1]=='small-electric-pole'
        assert dist(a,b)<=7.5,(a,b)
        power.update((b[0]+i,b[1]+j) for i in range(-2,3) for j in range(-2,3))
    assert occupied[68,-4][1:]==('transport-belt',8)
    for y in range(-19,-16): assert occupied[68,y][1:]==('transport-belt',8)
    amounts={}
    for pos,d in DRILLS.items():
        assert own[pos][2]&power,('power',pos)
        x,y=pos
        ore={(x+i,y+j) for i in range(-2,3) for j in range(-2,3)}
        assert all(original.get(q,0)==stone.get(q,0) for q in ore)
        amounts[pos]=sum(stone.get(q,0) for q in ore)
        assert amounts[pos]>0
        dx,dy=STEP[d]
        q=x+2*dx,y+2*dy
        seen=set()
        while q!=(76,3):
            assert q not in seen and occupied[q][1]=='transport-belt',q
            seen.add(q)
            dx,dy=STEP[occupied[q][2]]
            q=q[0]+dx,q[1]+dy
        for x in (70,72,74,76):
            assert (x,3) in seen|{q}
            assert occupied[x,4][1:]==('inserter',0)
            assert occupied[x,6][1] in ('stone-furnace','steel-furnace')
    print('Stone in surveyed drill radii (shared with neighboring drills):',amounts)
    print(len(cells),'clear, powered and reachable tiles. Both drill outputs reach all four kilns.')
    print('Nominal 210 stone/min at seven drills. Four stone furnaces consume 150 for 75 bricks/min.')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--plan',action='store_true')
    ap.add_argument('--check',action='store_true')
    if ap.parse_args().plan: build()
    check()
    print(plan())

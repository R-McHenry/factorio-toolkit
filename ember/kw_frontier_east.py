"""Powered chain to the basin and an offensive mine wave for the northern nests.

Run python -B kw_frontier_east.py --build --plan in ember. The plan fragment
expects kw_basin_coal as basinFuel after frontFuel. Release eastMillOne after
frontMill, and basinNorth after frontPit. All stamps wait only for their inputs.
"""
from collections import Counter
from pathlib import Path
from math import dist,ceil,floor
import json
import re
import sys

from fk.api import Catalog,read_layout
from spine_build import Parts
from kw_basin import FUEL,TOP,BASE
from kw_eastmill import NORTH,SOUTH

# Ordered by construction reach. Each entry needs only one cross-stamp wire.
# The fuel mine's vertical line supplies both the port at (414,-125) and
# the bridge to the east. The copper end can power the attack without drills.
POSTS={
 'Gate':((318,-70),'done secondOre and built minePort',(308,-54),
         [(312,-60),(315,-65),(315,-70)]),
 'Mill':((364,-75),'done frontGate',(315,-70),
         [(315,-76),(321,-76),(327,-76),(332,-76),(337,-76),
          (343,-76),(349,-76),(355,-76),(361,-76),
          *((321,y) for y in (-83,-90,-96,-102,-108)),
          (327,-108),(333,-108),(339,-108)]),
 'Fuel':((414,-125),'done frontMill',(361,-76),
         [(x,-76) for x in (367,373,379,385,391,397,403,405)]),
 'Gap':((464,-75),'done basinFuel',(405,-94),
        [*((x,-94) for x in range(411,466,6)),(467,-88),(467,-82),(467,-75)]),
 'Pit':((514,-125),'done frontGap',(465,-94),
        [*((x,-94) for x in range(471,508,6)),
         (510,-100),(510,-107),(511,-113),(514,-119),(514,-122)]),
 'Tip':((514,-152),'done frontPit',(514,-122),
        [(517,y) for y in (-128,-134,-140,-146,-152)])}
WAVE='kw_frontier_wave'
START=(270,-22)


def stamp(post):
    return 'kw_frontier_'+post.lower()


def terrain():
    survey=json.loads(Path('kw_prospect.json').read_text())
    blocked=set(map(tuple,survey['water']))
    for x,y,r,b in survey['cliffs']:
        blocked.update((i,j) for i in range(floor(x),ceil(r)) for j in range(floor(y),ceil(b)))
    targets={(x,y):n for x,y,n in survey['nests'] if 486<=x<=517 and -209<=y<=-176}
    assert len(targets)==7 and sum(k.endswith('spawner') for k in targets.values())==2
    return blocked,set(map(tuple,survey['chunks'])),targets


def wave():
    # Fifteen mines for each nest, six for each worm. One order and no
    # waits within it so the longer flights are dispatched together.
    blocked,_,targets=terrain()
    used=set()
    for i in range(15):
        for (x,y),n in sorted(targets.items(),key=lambda t:t[0][1]):
            if i>=6 and not n.endswith('spawner'): continue
            options=[(x+a,y+b) for a in range(-5,6) for b in range(-5,6)]
            free=[q for q in options if q not in blocked and q not in used and
                  all(max(abs(q[0]-u),abs(q[1]-v))>=3 for u,v in targets)]
            pick=min(free,key=lambda q:(dist((x,y),q),q))
            used.add(pick)
            yield pick


def build():
    for post,(port,_,_,poles) in POSTS.items():
        p=Parts()
        for q in poles:p.pole(*q)
        p.put('roboport',*port)
        p.save(stamp(post))
    p=Parts()
    for q in wave():p.put('land-mine',*q)
    p.save(WAVE)


def plan():
    rows=[]
    for post,(_,wait,root,poles) in POSTS.items():
        rows.extend(['[','  when '+wait,f'  front{post}: paste {stamp(post)}.fkp @0,0 ghosts strict',
                     '  wire @%d,%d small-electric-pole @%d,%d small-electric-pole copper'%(*root,*poles[0]),']'])
    rows.extend(['[','  when built frontTip and free land-mine >= 60 and (robots construction idle >= 50 or free land-mine >= 120)',
                 f'  basinWave: paste {WAVE}.fkp @0,0 ghosts',']'])
    return '\n'.join(rows)


def check():
    cat=Catalog.load()
    blocked,chunks,targets=terrain()
    occupied={}
    ours={stamp(s) for s in POSTS}|{WAVE}
    plan_text=Path('kilnway.plan').read_text()
    pastes=set(re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',plan_text))
    pastes.update((name,'0','0') for name in (NORTH,SOUTH,TOP,BASE,FUEL))
    for stem,a,b in pastes:
        if stem in ours:continue
        l=read_layout(stem+'.fkp')
        for e in l.entities.values():
            for x,y in l.cells(cat,e):occupied[x+int(a),y+int(b)]=stem
    assert occupied[308,-54]=='kw_ore2' and occupied[START]=='kw_port'
    reach=cat.entity('roboport')['construction_radius']
    ports={START}
    live={(308,-54)}
    def check_stamp(stem):
        l=read_layout(stem+'.fkp')
        for e in l.entities.values():
            for q in l.cells(cat,e):
                assert q not in occupied,(q,stem,occupied.get(q))
                assert q not in blocked and (q[0]//32,q[1]//32) in chunks,('terrain',q)
                assert q[0] not in (310,311) or not -86<=q[1]<=-42,('plate turn',q)
                assert q[1] not in (-87,-88) or q[0]>324,('plate corridor',q)
                assert any(max(abs(q[0]-x),abs(q[1]-y))<reach for x,y in ports),('reach',q)
                occupied[q]=stem
        return l

    def energize(l,root,first):
        links=[(root,first)]
        assert root in live,root
        for w in l.wires:
            if w.colour=='copper':links.append((l.xy(l.entities[w.a]),l.xy(l.entities[w.b])))
        for _ in links:
            for p,q in links:
                assert dist(p,q)<=7.5,(p,q)
                if p in live or q in live:live.update((p,q))
        required={l.xy(e) for e in l.entities.values() if e.name=='small-electric-pole'}
        assert required<=live,required-live
    last=START
    for post,(port,_,root,poles) in POSTS.items():
        l=check_stamp(stamp(post))
        energize(l,root,poles[0])
        if post=='Fuel':
            energize(read_layout(FUEL+'.fkp'),(405,-76),(405,-82))
        assert max(abs(port[0]-last[0]),abs(port[1]-last[1]))<=50
        footprint=next(l.cells(cat,e) for e in l.entities.values() if e.name=='roboport')
        assert any(max(abs(x-i),abs(y-j))<=2 for x,y in live for i,j in footprint),('power',port)
        ports.add(port)
        last=port
    assert {(405,-76),(514,-119),(339,-108)}<=live
    l=check_stamp(WAVE)
    mines={l.xy(e) for e in l.entities.values() if e.name=='land-mine'}
    assert len(mines)==60 and mines==set(wave())
    for t,k in targets.items():
        assert min(max(abs(x-t[0]),abs(y-t[1])) for x,y in mines)>=3
        assert sum(dist(t,q)<=5 for q in mines)>=(15 if k.endswith('spawner') else 6)
        assert dist(last,t)>=34
    print('Verified 6 connected relays and',len(live)-1,'powered poles including coal')
    print('60 mines near',dict(Counter(targets.values())),'with rear port at',last)
    print('Every tile surveyed, both plate exits clear')


if __name__=='__main__':
    if '--build' in sys.argv:build()
    check()
    if '--plan' in sys.argv:print(plan())

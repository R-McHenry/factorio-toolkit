"""Southeast crude, gas and the science lane. Run in ember with PYTHONPATH=C:/fk.

Use --check to verify the saved layouts, --plan for the two replacement
orders, and a replay name for field counts without starting a game.
"""
from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path
import re
import sys

from fk.api import Catalog,read_layout,write_layout
from spine_build import Parts
from kw_sour import STEP

LANE='kw_petrol_lane'
LINK='kw_petrol_link'


def source(name):
    return read_layout(name+'.fkp')


def tunnel(l,runs):
    by_pos={l.xy(e):e for e in l.entities.values()}
    add,remove=[],set()
    for x,y,d,n,*width in runs:
        dx,dy=STEP[d]
        span=width[0] if width else 6
        assert 3<=span<=6
        for i in range(span*n):
            q=x+dx*i,y+dy*i
            e=by_pos[q]
            assert e.name=='transport-belt' and (l.dir(e) or 0)==d and e.key not in remove
            remove.add(e.key)
            if i%span in (0,span-1):
                attr={'ug':'in' if i%span==0 else 'out'}
                add.append(l.entity(e.key,'underground-belt',*q,d,attr))
    return l.with_entities(add=add,remove=remove)


def compact():
    # Keep every turn, pickup, splitter and junction intact.
    l=tunnel(source('sb_chemfeed'),[(93,102,4,2),(110,88,0,4),
             # The second iron stack ends at y57. Its ore and coal belts
             # discharge south at x128 and x138. Keep the entire junction
             # below ground, including when the ore stack finishes first.
             (116,58,4,1),(122,58,4,2,5),(135,58,4,1,5),
             (140,57,0,1),(141,46,4,9)])
    return replace(l,name=LANE)


def build():
    write_layout(compact(),LANE+'.fkp')
    if '--lane-only' in sys.argv:return
    p=Parts()
    # Run over the tank. The plastic plants can consume the refinery gas
    # immediately and installing the tank later needs no pipe replacement.
    for x in range(114,119):p.put('pipe',x,98)
    for y in (99,100):p.put('pipe',118,y)
    p.save(LINK)


def plan():
    return '''[
  when done eastBus
  chemLane: paste kw_petrol_lane.fkp @0,0 ghosts strict
]
[
  when done header
  gasBridge: paste kw_petrol_link.fkp @0,0 ghosts strict
]'''


def check():
    cat=Catalog.load()
    plan_text=Path('kilnway.plan').read_text()
    modules=set(re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',plan_text))
    modules-= {(s,'0','0') for s in ('sb_chemfeed',LANE,LINK)}
    if LANE+'.fkp' in plan_text:
        assert 'sb_chemfeed.fkp' not in plan_text and LINK+'.fkp' in plan_text
    from fk.api import read_reading
    initial=read_reading('history90_layout.json').layout
    ports={initial.xy(e) for e in initial.entities.values() if e.name=='roboport'}-{(-7,38),(-33,34)}
    occupied,belts,boxes,poles={}, {}, {}, set()
    jacks=set()
    arms={}
    for stem,a,b in sorted(modules)+[(LANE,'0','0'),(LINK,'0','0')]:
        l=source(stem)
        for e in l.entities.values():
            x,y=l.xy(e)
            q=x+int(a),y+int(b)
            d=l.dir(e) or 0
            if e.name=='small-electric-pole':poles.add(q)
            if e.name=='roboport':ports.add(q)
            if e.name=='pumpjack': jacks.add(q)
            if e.name.endswith('inserter'):arms[q]=(e.name,d)
            if cat.has_fluid_boxes(e.name):
                boxes[q]=cat.fluid_boxes(e.name,q,d,recipe=dict(e.attrs).get('recipe'))
            for i,j in l.cells(cat,e):
                pos=i+int(a),j+int(b)
                if stem in (LANE,LINK):
                    assert pos not in occupied,(stem,pos,occupied.get(pos))
                occupied[pos]=stem
                if e.name in ('transport-belt','underground-belt','splitter'):
                    belts[pos]=(e.name,d,dict(e.attrs).get('ug'))

    # Each pumpjack output has to reach the crude intake of every refinery.
    # Track individual fluid boxes, including the return path to plastic
    # when BOTH the storage tank and sixth refinery are still ghosts.
    mouths={}
    for q,items in boxes.items():
        for box in items:
            for c in box.conns:mouths[c.tile,c.type,c.dir]=((q,box.box),c)
    g=defaultdict(set)
    for (q,kind,d),(node,c) in mouths.items():
        dx,dy=STEP[d]
        for i in range(1,(c.reach or 1)+1):
            nxt=mouths.get(((q[0]+dx*i,q[1]+dy*i),kind,(d+8)%16))
            if nxt:
                g[node].add(nxt[0])
                break

    def reach(q,fluid,skip=()):
        start=q,next(b.box for b in boxes[q] if b.fluid==fluid)
        seen,pending={start},[start]
        while pending:
            p=pending.pop()
            for n in g[p]:
                assert p in g[n],(p,n)
                if n in seen or n[0] in skip:continue
                seen.add(n)
                pending.append(n)
        fluids={b.fluid for xy,i in seen for b in boxes[xy] if b.box==i and b.fluid}
        assert fluids=={fluid},fluids
        return {xy for xy,_ in seen}

    priority='kw_ignition_core.fkp' in plan_text
    first=128 if priority else 116
    anchor=(first,104)
    crude=reach(anchor,'crude-oil')
    gas=reach(anchor,'petroleum-gas',((116,100),(146,104)))
    assert len(jacks)==7 and jacks<=crude,(jacks-crude)
    assert {(x,104) for x in range(first,141,6)} <= crude&gas
    assert {(98,96),(102,96),(106,96),(213,50)}<=gas
    assert (146,104) in crude and (146,104) in reach(anchor,'petroleum-gas')
    if priority:
        assert {(178,173),(185,173)}<=crude&gas
        assert (156,104) in crude
    if priority or 'kw_flightpath_refine.fkp' in plan_text:
        assert {(x,154) for x in (175,182,189)}<=crude&gas
    print('Seven pumpjacks feed the refinery header. Petroleum reaches sulfur and plastic without the tank.')

    # Mounting reach and pole overlap for the actual distant well sites.
    linked={(8,8)}
    for _ in ports:
        linked|={q for q in ports if any(max(abs(q[0]-x),abs(q[1]-y))<=50 for x,y in linked)}
    assert {(174,134),(174,182),(174,229)}<=linked
    for x,y in jacks:
        assert any(max(abs(x-i),abs(y-j))<=3 for i,j in poles)
        assert any(max(abs(x-i),abs(y-j))<=54 for i,j in linked)

    def walk(q,goal):
        seen=set()
        while q!=goal:
            assert q not in seen and q in belts,(q,goal)
            seen.add(q)
            n,d,end=belts[q]
            dx,dy=STEP[d]
            if end=='in':
                out=next(((q[0]+i*dx,q[1]+i*dy) for i in range(2,6)
                          if belts.get((q[0]+i*dx,q[1]+i*dy))==(n,d,'out')),None)
                assert out,('broken tunnel',q)
                q=out
            else:q=q[0]+dx,q[1]+dy
        assert q in belts
        return seen|{q}

    coal=walk((42,60),(106,99))
    assert all((x,60) in coal for x in range(42,55,3))
    plastic=walk((107,100),(200,46))
    for x,lo,hi in [(128,127,131),(138,135,139)]:
        assert belts[x,57][:2]==('transport-belt',8)
        assert (x,58) not in belts and (x,58) not in plastic
        assert belts[lo,58]==('underground-belt',4,'in')
        assert belts[hi,58]==('underground-belt',4,'out')
        assert {(lo,58),(hi,58)}<=plastic
    assert belts[200,46]==belts[200,47]==('splitter',4,None)
    plastic|=walk((201,47),(209,51))
    assert belts[201,46][1]==4
    for x in (98,102,106):
        assert (x,99) in coal and arms[x,98]==('inserter',8)
        for i in (x-1,x+1):
            assert (i,100) in plastic and arms[i,98]==('long-handed-inserter',0)
    walk((210,51),(212,53))
    assert arms[211,51]==('inserter',4) and occupied[212,51] in ('kw_sour','kw_flightpath_sour')
    for x,y in plastic:
        if (x,y) in ((107,100),(209,51)):continue
        k=belts[x,y][0]
        if k=='underground-belt':
            assert occupied[x,y]==LANE
    def cells(l):return {(e.name,l.xy(e),l.dir(e) or 0,e.attrs) for e in l.entities.values()}
    assert cells(compact())==cells(source(LANE))
    old=Counter(e.name for e in source('sb_chemfeed').entities.values())
    new=Counter(e.name for e in source(LANE).entities.values())
    new.subtract(old)
    print('Coal, three plastic machines, resin and science junctions checked. Lane change',dict(new))


def report(record):
    from kw_materials import observe,progress
    rows,metal,views,_=observe(record)
    tick,s=views[-1]
    print(record,'survey at',round(tick/3600,2),'minutes')
    lane=LANE if any(s.get((x,46,'underground-belt')) for x in (141,147,153)) else 'sb_chemfeed'
    for name in ('sb_oil','kw_generation_coal','kw_crude','kw_wells','kw_refine','kw_sour','kw_poly',lane,LINK):
        print(name,*progress(name,s))
    print('Tank and jack presses',*[metal[-1]['plants'].get(p) for p in ('189,72','189,88')])
    print('East tanks and refineries',metal[-1]['oil'])
    for k in ('pumpjack','oil-refinery','storage-tank','chemical-plant','transport-belt','underground-belt'):
        print(k,'stock and owed',rows[-1]['stock'].get(k,0),rows[-1]['owed'].get(k,0))


if __name__=='__main__':
    if '--check' not in sys.argv:build()
    check()
    if '--plan' in sys.argv: print(plan())
    for arg in sys.argv[1:]:
        if not arg.startswith('--'): report(arg)

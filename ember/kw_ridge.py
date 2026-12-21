"""Northern copper. Regenerate stamps with python -B kw_ridge.py in ember.

Pass --check to verify saved layouts, --plan to print the replacement orders.
Append an optional field record name for a runtime report.
No existing plan or layout is overwritten by the generator.
"""
from kw_shopreach import REACH
from collections import Counter
from math import dist
from pathlib import Path
import re
import sys
from fk.api import Catalog, read_layout
from spine_build import Parts

SOURCE = 'kw_ridge_south'
MORE = 'kw_ridge_north'
MILL = 'kw_ridge_mill'
STEP = {0:(0,-1), 4:(1,0), 8:(0,1), 12:(-1,0)}
# Include explicit links because ghosts can be built in any order.
JOINS = {SOURCE:[[(25,-173),(25,-180),(25,-187),(25,-194),(25,-201),
                  (25,-205),(19,-205),(15,-209),(19,-213),(25,-213),(31,-213)],
                 [(25,-205),(31,-205)]],
         MORE:[[(19,-213),(15,-217),(19,-221),(25,-221),(31,-221)]],
         MILL:[[(101,44),(101,46),(104,46),(106,46),(109,46)],
               [(101,46),(101,52),(104,52),(106,52),(109,52)],
               [(101,52),(101,56),(104,56),(106,56),(109,56)]]}


def build():
    # Two matching rows on each belt. Offset alternate rows by one to
    # keep the corner drills on the ore and the two guard posts intact.
    for stem,y,spine in [(SOURCE,-209,34),(MORE,-217,35)]:
        p=Parts()
        for x in range(16,32,3):
            shift=int(stem==MORE)
            p.put('electric-mining-drill',x+shift,y-2,'S')
            p.put('electric-mining-drill',x+1-shift,y+2,'N')
        p.row(16,spine-1,y)
        p.col(spine,y,-204)
        for x,k in sorted({q for line in JOINS[stem] for q in line[1:]}):
            p.pole(x,k)
        if stem==SOURCE:
            # Two lanes from each bank merge in one splitter. A full southern
            # pair can feed the original stack even before the upper pair.
            p.put('splitter',34,-203,'S')
            p.row(31,34,-202,'W')
            p.col(30,-202,-201)
            for k in range(-200,-140,6):
                p.under(30,k,k+5)
            p.save(stem,'''module SouthBank box (15,-213) (35,-141) {
  site = Literal<file="kw_ridge_south.ent"> @(0,0)
  port second: in copper-ore @(35,-203,n)
  port trunk: out copper-ore @(30,-141,s)
}
south = SouthBank @(0,0)
''')
        else:
            p.save(stem,'''module NorthBank box (15,-221) (35,-204) {
  site = Literal<file="kw_ridge_north.ent"> @(0,0)
  port ore: out copper-ore @(35,-204,s)
}
north = NorthBank @(0,0)
''')
    p=Parts()
    # Continue the two mixed ore and coal belts. The plate belt is already
    # there. Leave a clear route for the existing eastbound circuit branch.
    p.col(100,46,57)
    p.col(110,46,48)
    p.under(110,49,51)
    p.col(110,52,56)
    # Dead end beside the final arm. Going south would mix ore and coal
    # onto the plastic turn on the very next tile at (110,58).
    p.row(110,110,57)
    for x,k in sorted({q for line in JOINS[MILL] for q in line[1:]}):
        p.pole(x,k)
    pair = Parts()
    for x,d in ((-4,'W'),(-1,'W'),(1,'E'),(4,'E')):
        pair.put('inserter',x,1,d)
    for x in (-2,3):
        pair.put('steel-furnace',x,1)
    Path('kw_ridge_pair.ent').write_text('\n'.join(pair.lines)+'\n', encoding='utf8')
    p.save(MILL,'''module CopperPair box (-4,0) (4,1) {
  cells = Literal<file="kw_ridge_pair.ent"> @(0,0)
}
module Tail box (100,46) (110,57) {
  supply = Literal<file="kw_ridge_mill.ent"> @(0,0)
  a = CopperPair @(105,46)
  b = CopperPair @(105,52)
  c = CopperPair @(105,54)
  d = CopperPair @(105,56)
  port oreL, coalL: in copper-ore | coal @(100,46,n)
  port coalR, oreR: in coal | copper-ore @(110,46,n)
}
tail = Tail @(0,0)
''')


def orders(stem):
    name={SOURCE:'northpit', MORE:'extraCu', MILL:'extraCopperMill'}[stem]
    yield f'  {name}: paste {stem}.fkp @0,0 ghosts strict'
    for line in JOINS[stem]:
        for a,b in zip(line,line[1:]):
            yield '  wire @%d,%d small-electric-pole @%d,%d small-electric-pole copper'%(*a,*b)


def plan():
    return '\n'.join([*orders(SOURCE),']','[','  when done northpit and done bus',
                      *orders(MORE),']','[','  when done extraCu and done cuMill and built n3',
                      *orders(MILL),']'])


def layout(stem):
    return read_layout(stem+'.fkp')


def survey(drills,cells):
    # North copper excerpt of ember2survey.txt at the 90 minute save.
    field = Path('kw_ridge_ore.csv')
    ore = {(x,y):a for row in field.read_text().splitlines()[1:]
           for x,y,a in [map(int,row.split(','))]}
    tiles = [{(i,j) for i in range(x-2,x+3) for j in range(y-2,y+3)} & ore.keys()
             for x,y in drills]
    assert set.union(*tiles)==ore.keys() and len(ore)==202
    amounts = [sum(ore[p] for p in s) for s in tiles]
    assert min(amounts)>1500 and sum(ore.values())==431674
    print('Copper survey',len(ore),'tiles covered,',sum(ore.values()),
          'ore, minimum per drill',min(amounts),'before overlap')
    source = Path('ember2survey.txt')
    if not source.exists():
        return
    for row in source.read_text().splitlines():
        if row.startswith('resource copper-ore'):
            assert ore == {(int(x),int(y)):int(a)
                           for x,y,a in re.findall(r'(-?\d+),(-?\d+)=(\d+)',row)
                           if -250<int(y)<-165}
        if row.startswith(('blocked ','ungenerated ')):
            for x,y,n in re.findall(r'(-?\d+),(-?\d+)(?:\+(\d+))?',row):
                if not -221<=int(y)<=57:continue
                for i in range(int(x),int(x)+int(n or 1)):
                    assert (i,int(y)) not in cells,('terrain',i,y)


def selected(plan_text):
    source='kw_headwater_copper' if 'kw_headwater_copper.fkp' in plan_text else SOURCE
    head='kw_headwater_mill' if 'kw_headwater_mill.fkp' in plan_text else 'kilnway_copper'
    return (source,MORE,MILL),head


def routes(plan_text=None):
    cat = Catalog.load()
    if plan_text is None:plan_text=Path('kilnway.plan').read_text()
    sources,head=selected(plan_text)
    for name in (*sources,head):
        assert plan_text.count('paste '+name+'.fkp @0,0 ')==1,name
    occupied, belts, drills, bank, poles, loads, ports = {}, {}, {}, set(), set(), [], []
    for stem,a,b in set(re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',plan_text)):
        if stem in (*sources,'cascademine','kw_north'): continue
        l=layout(stem)
        for e in l.entities.values():
            for i,j in l.cells(cat,e):
                occupied[i+int(a),j+int(b)] = stem
    # Shared stamps stay in place. Check both old and new equipment here.
    own = {}
    arms={}
    for stem in ('reachn1','reachn2','reachn3','kilnway_intake',head,'sb_head',*sources):
        l = layout(stem)
        for e in l.entities.values():
            q=l.xy(e)
            x,y=q
            d=l.dir(e) or 0
            foot=l.cells(cat,e)
            if stem in sources:
                for p in foot:
                    assert p not in occupied and p not in own,(p,occupied.get(p),own.get(p))
                    own[p]=stem
                if e.name in ('electric-mining-drill','inserter'): loads.append(foot)
            if e.name=='small-electric-pole': poles.add(q)
            if e.name=='roboport': ports.append(q)
            if e.name=='electric-mining-drill':
                dx,dy=STEP[d]
                drills[q]=x+2*dx,y+2*dy
            if e.name=='inserter' and stem==head:
                arms[q]=d
                loads.append(foot)
            if e.name in ('steel-furnace','stone-furnace') and stem in (MILL,head):
                if stem=='kw_headwater_mill':
                    assert e.name=='stone-furnace'
                    assert f'upgrade @{x},{y} stone-furnace steel-furnace' in plan_text
                else:assert e.name=='steel-furnace'
                bank.add(q)
            if e.name in ('transport-belt','underground-belt','splitter'):
                for p in foot:
                    assert p not in belts,p
                    belts[p]=e.name,d,dict(e.attrs).get('ug')
    survey(drills,own)
    assert len(drills)==24 and len(bank)==20
    assert Counter((y, y>k) for (i,k),(x,y) in drills.items())=={
        (y,side):6 for y in (-217,-209) for side in (True,False)}
    assert all(occupied[105,k]=='sb_head' for k in (47,53,55,57))
    for stem in JOINS:
        for line in JOINS[stem]:
            for a,b in zip(line,line[1:]):
                assert a in poles and b in poles and dist(a,b)<=7.5,(a,b)
    coverage = {(x+i,y+j) for x,y in poles for i in range(-2,3) for j in range(-2,3)}
    for pts in loads: assert coverage & pts,('unpowered',pts)
    assert ports[-1]==(22,-170)
    for (x,y),(i,j) in zip([(-14,-23),*ports],ports):
        assert max(abs(x-i),abs(y-j))<=2*cat.entity('roboport')['logistic_radius']
    radius=cat.entity('roboport')['construction_radius']
    assert occupied[REACH] and occupied[22,-170]=='reachn3'
    for x,y in own:
        assert any(-radius<=x-i<radius and -radius<=y-j<radius
                   for i,j in [*ports,REACH]), ('reach',x,y)

    def walk(q,goal):
        seen=set()
        while q!=goal:
            assert q not in seen and q in belts,(q,goal)
            seen.add(q)
            name,d,ug=belts[q]
            if name=='splitter' and q in ((34,-203),(35,-203)):
                q=34,-202
                continue
            dx,dy=STEP[d]
            if ug=='in':
                end=next(((q[0]+dx*k,q[1]+dy*k) for k in range(2,6)
                          if belts.get((q[0]+dx*k,q[1]+dy*k))==(name,d,'out')),None)
                assert end, ('unpaired',q)
                q=end
            else:q=q[0]+dx,q[1]+dy
        assert q in belts
        return seen|{q}

    path=set().union(*(walk(q,(105,31)) for q in drills.values()))
    assert belts[105,31]==belts[106,31]==('splitter',8,None)
    if sources[0]=='kw_headwater_copper':
        assert belts[30,-170]==('underground-belt',8,'in')
        assert belts[30,-165]==('underground-belt',8,'out')
        assert (30,-166) not in path and (30,-180) in path
    for x,ore,coal in ((100,105,98),(110,106,110)):
        path |= walk((ore,32),(x,57))
        if head=='kw_headwater_mill':
            tap=coal+1
            assert belts[tap,26]==('transport-belt',4,None) and arms[tap,27]==0
            path |= walk((tap,28),(x,57))
            path.add((tap,26))
        else:
            assert belts[coal-1,27]==('splitter',4,None)
            path |= walk((coal,27),(x,57))
    # Readings key splitters by their anchor. The right input of the
    # mine merger is part of (34,-203), not an independent placement.
    path.remove((35,-203))
    path |= walk((105,34),(110,63))
    assert belts[110,57]==('transport-belt',4,None)
    assert (111,57) not in occupied and (111,57) not in own
    assert occupied[110,58]=='kw_petrol_lane'
    assert all((x,y) in path for x in (100,105,110) for y in (47,53,55,57))
    for x,y in bank:
        assert x in (103,108)
        d=12 if x==103 else 4
        s=layout(head if y<=45 else MILL)
        arms={(s.xy(e),s.dir(e)) for e in s.entities.values() if e.name=='inserter'}
        for i in ((101,104) if x==103 else (106,109)):
            assert ((i,y),d) in arms,(i,y)
    print('24 drills, 20 furnaces, both fuel feeds and bus outlet connected')
    return {q:belts[q][0] for q in path},drills,ports,bank


def check():
    from foundry_numbers import bill
    from kw_cuscale import check as check_taps
    plan_text=Path('kilnway.plan').read_text()
    sources,head=selected(plan_text)
    path=routes(plan_text)
    check_taps(plan_text,path[0])
    before=Counter(e.name for stem in ('kw_north','cascademine') for e in layout(stem).entities.values())
    after=Counter(e.name for stem in sources for e in layout(stem).entities.values())
    delta=bill(after)
    delta.subtract(bill(before))
    print('Orders',after)
    print('Net extra',sum(after.values())-sum(before.values()),'placements',
          *(k+'='+str(round(delta[k],1)) for k in ('iron-plate','copper-plate','steel-plate','stone-brick')))
    return path


def report(record,path,drills,ports,bank):
    # Use the same full survey as the two eastern iron mines.
    from kw_materials import observe, progress
    _,metal,surveys,_=observe(record)
    tick,site=surveys[-1]
    def states(points,kind):
        return Counter(site.get((*q,kind),{}).get('doing') or
                       site.get((*q,kind),{}).get('state','absent') for q in points)
    def at(q):
        if q==(105,49) and (*q,'splitter') in site:
            return site[(*q,'splitter')]
        return site.get((*q,path[q]),{})
    pending={q:at(q).get('state','absent') for q in path}
    print(record, round(tick/3600,2),'minutes')
    sources,_=selected(Path('kilnway.plan').read_text())
    for stem in sources:
        print(stem,*progress(stem,site))
    print('Ports',states(ports,'roboport'),'Drills',states(drills,'electric-mining-drill'))
    active=Counter()
    for q in bank:
        part=next((v for n in ('steel-furnace','stone-furnace')
                   if (v:=site.get((*q,n))) and v.get('state')=='standing'),None)
        if part:active[part.get('doing') or 'standing']+=1
        elif any((*q,n) in site for n in ('steel-furnace','stone-furnace')):active['ghost']+=1
        else:active['absent']+=1
    print('Furnaces',active)
    print('Belts',Counter(pending.values()),'first missing',
          sorted((q for q,state in pending.items() if state!='standing'),key=lambda q:q[1])[:12])
    for q in ((30,-201),(30,-46),(105,22),(105,48),(110,63)):
        print(q,at(q).get('holds',pending[q]))
    for sample in metal[-3:]:
        print(round(sample['minute'],2),sample.get('north'),sample.get('copper'))


if __name__=='__main__':
    if '--check' not in sys.argv:build()
    path=check()
    if '--plan' in sys.argv:print(plan())
    for record in sys.argv[1:]:
        if not record.startswith('--'):
            report(record,*path)

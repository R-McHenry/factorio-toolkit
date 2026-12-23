"""A 600 iron/min parallel smelter and its western quarry.

Run in ember with PYTHONPATH=C:/fk. Use --check to inspect existing stamps
and --plan to print the orders. Requires kw_westfuel.orders() in the plan.
"""
from collections import Counter
from math import dist
from pathlib import Path
import re
import sys
from fk.api import Catalog,read_layout,read_reading
from spine_build import Parts
from kw_eastmill import STEP
from kw_westfuel import NAME as FUEL
from kw_masonry import terrain
import json

PORT='kw_westmill_port'
PITPORT='kw_westmill_relay'
ROAD='kw_westmill_road'
ANCHOR='kw_westmill_anchor'
FORK=(-156,7)
APPROACH=[(-130,48),(-133,42),(-136,37),(-139,32),(-143,26),(-146,21),(-149,16),(-153,10)]
PIT='kw_westmill_pit'
BLEND='kw_westmill_bridge'
BANK='kw_westmill_bank'
BINS='kw_westmill_bins'
END='kw_westmill_end'
PORTS=[(-7,54),(-56,41),(-106,47)]
LINKS={PORT:((-50,41),(-53,41)),PITPORT:((-60,56),(-65,56)),ROAD:((-108,49),(-114,49)),
       ANCHOR:((-127,54),APPROACH[0]),PIT:((-127,54),(-128,61)),BLEND:((-120,49),(-118,55)),BANK:((-76,56),(-78,56)),BINS:((-71,56),(-71,61))}
ROWS=[(-157,76),(-156,84)]
OUT=(-60,60)


def plan():
    lines=[]
    def track(label,stem,when):
        lines.extend(['[','  when '+when,f'  {label}: paste {stem}.fkp @0,0 ghosts strict'])
        if stem in LINKS:
            a,b=LINKS[stem]
            lines.append('  wire @%d,%d small-electric-pole @%d,%d small-electric-pole copper'%(*a,*b))
        lines.append(']')
    lines.extend(['[','  at 94m15s','  when done starterReach and done copper','  moveWest: decon -33,34,-33,34',']'])
    track('westRelay',PORT,'done moveWest')
    track('westQuarry',PITPORT,'done westRelay and done westFuel')
    track('westRoad',ROAD,'done westQuarry')
    lines.extend(['[','  when done westQuarry and stands roboport >= 8',
                  '  westBooster: paste kw_port.fkp @-81,47 ghosts strict',']'])
    track('westAnchor',ANCHOR,'done westRoad and stands roboport >= 13 and (made roboport >= 10 or research land-mine)')
    track('westDig',PIT,'done westRoad')
    track('westMix',BLEND,'done westRoad')
    track('westRow',BANK,'done westRelay')
    track('westBins',BINS,'done westRelay')
    lines.extend(['[','  when done westBins',
                  '  westPlug: decon -60,60,-60,60','  when built westPlug',
                  '  westLink: paste kw_westmill_end.fkp @0,0 ghosts strict',']',
                  '[','  when built westBins and free fast-inserter >= 12'])
    for x in (-72,-69):
        for y in (59,61):lines.append(f'  upgrade @{x},{y} inserter fast-inserter')
    lines.append(']')
    return '\n'.join(lines)


def build_relays():
    p=Parts()
    p.pole(-53,41)
    p.put('roboport',*PORTS[1])
    p.save(PORT)
    p=Parts()
    for q in [(-65,56),(-71,56),(-76,56),(-78,49)]:p.pole(*q)
    for x in range(-84,-109,-6):p.pole(x,49)
    p.put('roboport',*PORTS[2])
    p.save(PITPORT)
    p=Parts()
    for x in range(-114,-127,-6):p.pole(x,49)
    p.pole(-127,54)
    p.save(ROAD)
    p=Parts()
    for q in APPROACH:p.pole(*q)
    p.put('roboport',*FORK)
    p.save(ANCHOR)

def build():
    build_relays()
    p=Parts()
    for x,y in ROWS:
        for i in range(x,x+15,3):
            p.put('electric-mining-drill',i,y-2,'S')
            p.put('electric-mining-drill',i,y+2,'N')
    p.row(-157,-141,76)
    p.row(-156,-142,84)
    p.col(-141,78,84,'N')
    # Each ten-drill row has its own route all the way to the furnaces.
    p.row(-141,-139,77)
    p.row(-140,-140,76)
    p.col(-139,59,76,'N')
    p.row(-139,-117,58)
    p.col(-138,61,77,'N')
    p.row(-138,-117,60)
    for q in [(-128,61),(-130,68),(-136,72),(-160,76),(-160,84)]:p.pole(*q)
    for x in (-154,-148,-142):
        for y in (72,80,88):p.pole(x,y)
    p.save(PIT,'''module IronPit box (-160,58) (-117,88) {
  rows = Literal<file="kw_westmill_pit.ent"> @(0,0)
  port upper: out iron-ore @(-117,58,e)
  port lower: out iron-ore @(-117,60,e)
}
site = IronPit @(0,0)
''')
    # The two ore lanes stay on the surface. A long arm carries only the
    # lower row's coal over both ore lines. No shared splitter is required.
    from spine_build import build as compile_module
    compile_module(BLEND)
    p=Parts()
    for x in (*range(0,29,4),30):
        for y in (-4,-1,1,4):p.pole(x,y)
    p.save(BANK,'''import StonePair from "kw_westmill_cell.fk"
module StoneBank box (0,-5) (31,5) {
  poles = Literal<file="kw_westmill_bank.ent"> @(0,0)
  bank = Stack<cell=StonePair,ore=iron-ore,recipe=iron-plate,product=iron-plate,n=16,along=plates> @(0,0,rot 3)
  port upper, coalUpper: in coal | iron-ore @(0,-5,w)
  port lower, coalLower: in iron-ore | coal @(0,5,w)
  port output: out iron-plate @(31,0,e)
}
site = StoneBank @(-108,60)
''')
    p=Parts()
    p.row(-76,-65,60)
    p.pole(-71,61)
    cap=' connect_to_logistic_network=true logistic_condition=\'{"comparator":"<","constant":320,"first_signal":{"name":"iron-plate","type":"item"}}\''
    for x in (-72,-69):
        for sign in (-1,1):
            p.put('inserter',x,60+sign,('S' if sign<0 else 'N')+cap)
            p.put('storage-chest',x,60+2*sign,'bar=1')
    p.save(BINS)
    p=Parts()
    p.put('underground-belt',-64,60,'E ug=in')
    p.put('underground-belt',-60,60,'E ug=out')
    p.save(END)


def check(p=None):
    cat=Catalog.load()
    blocked=terrain()[1]
    m=json.loads(Path('kw_masonry_survey.json').read_text())
    ore={(x,y):n for x,y,k,n in m['ore'] if k=='iron-ore'}
    chunks=set(map(tuple,m['chunks']))
    occupied={}
    belts={}
    def collect(l,s,a=0,b=0):
        for e in l.entities.values():
            for x,y in l.cells(cat,e):
                q=x+a,y+b
                occupied[q]=s,e.name,l.dir(e) or 0
                if e.name in ('transport-belt','underground-belt','splitter'):
                    belts[q]=e.name,l.dir(e) or 0,dict(e.attrs).get('ug')
    collect(read_reading('history90_layout.json').layout,'starter')
    if p is None:p=Path('kilnway.plan').read_text()
    placements=set(re.findall(r'paste ([-\w]+)\.fkp @(-?\d+),(-?\d+)',p))
    from kw_stores import alias
    bins=alias(BINS,p)
    # Count the checked two-row ore order once, in the PIT pass below.
    from kw_pitrows import LOW,HIGH,verify as verify_rows
    rows={(LOW,'0','0'),(HIGH,'0','0')}
    if placements & rows:
        assert rows<=placements and (PIT,'0','0') not in placements
        verify_rows()
        placements-=rows
    placements.add((FUEL,'0','0'))
    for s,a,b in placements:
        if s!=bins and not s.startswith('kw_westmill_'):collect(read_layout(s+'.fkp'),s,int(a),int(b))
    assert occupied[PORTS[0]][1]=='roboport'
    assert occupied[OUT][1:]==('transport-belt',4)
    assert occupied[-59,60][1:]==('transport-belt',4)
    assert occupied[-61,60][1:]==('transport-belt',0)
    assert occupied[-64,54]==(FUEL,'splitter',0)
    assert occupied[-64,53]==(FUEL,'transport-belt',0)
    assert occupied[-60,56][1]=='small-electric-pole'
    del occupied[OUT]
    relays={PORTS[0]}
    assert occupied[-50,41][1]=='small-electric-pole'
    live={(-60,56),(-50,41)}
    drills={}
    amounts=[]
    total=Counter()
    seen=set()
    def cheb(a,b):return max(abs(x-y) for x,y in zip(a,b))
    for s in (PORT,PITPORT,ROAD,PIT,BLEND,BANK,BINS,END,ANCHOR):
        l=read_layout((bins if s==BINS else s)+'.fkp')
        poles=set()
        use=[]
        relay=None
        for e in l.entities.values():
            q=x,y=l.xy(e)
            d=l.dir(e) or 0
            total[e.name]+=1
            if e.name=='electric-mining-drill':
                drills[q]=d
                veins={(i,j) for i in range(x-2,x+3) for j in range(y-2,y+3) if (i,j) in ore}
                amounts.append(sum(ore[t] for t in veins))
                seen.update(veins)
            if e.name=='small-electric-pole':poles.add(q)
            if e.name in ('inserter','long-handed-inserter','electric-mining-drill','roboport'):
                use.append((q,l.cells(cat,e)))
            if e.name=='roboport':relay=q
            if e.name=='storage-chest' or s==BINS and e.name=='inserter':
                assert min(cheb(q,r) for r in relays)<25
                if e.name=='inserter' and x!=-71:
                    cond=dict(e.attrs)['logistic_condition']
                    if isinstance(cond,str):cond=json.loads(cond)
                    assert cond['constant']==320 and cond['first_signal']['name']=='iron-plate'
            for t in l.cells(cat,e):
                assert t not in occupied,(t,s,occupied.get(t))
                assert t not in blocked and (t[0]//32,t[1]//32) in chunks,('terrain',s,t)
                assert min(cheb(t,r) for r in relays)<55,('reach',s,t)
        if relay:
            assert min(cheb(relay,r) for r in relays)<=50
            relays.add(relay)
        links=[(l.xy(l.entities[w.a]),l.xy(l.entities[w.b])) for w in l.wires if w.colour=='copper']
        if s in LINKS:links.append(LINKS[s])
        for _ in links:
            for a,b in links:
                assert dist(a,b)<=7.5
                if a in live or b in live:live.update((a,b))
        assert poles<=live,poles-live
        for q,foot in use:
            assert any(cheb(a,b)<=2 for a in live for b in foot),('power',s,q)
        collect(l,s)
    assert relays==set(PORTS)|{FORK}
    assert all(occupied[q][:2]==(ANCHOR,'small-electric-pole') for q in APPROACH)
    assert 'westAnchor: paste '+ANCHOR+'.fkp @0,0 ghosts strict' in p
    # Every chest formerly within the starter port's orange area remains served.
    active=[(-14,-23),(8,8),(33,41),(54,0),*PORTS]
    def inside(q,r):
        return all(-25<=a-b<25 for a,b in zip(q,r))
    for q,(_,kind,_) in occupied.items():
        if kind.endswith('-chest') and inside(q,(-33,34)):
            assert any(inside(q,r) for r in active),q
    for q in [(-81,47),FORK]:
        assert occupied[q][1]=='roboport'
        assert any(cheb(q,a)<=50 for a in PORTS)
    assert any(inside((-73,71),a) for a in [(-81,47),*PORTS])
    assert 'moveWest: decon -33,34,-33,34' in p
    assert min(amounts)>3500 and Counter(drills.values())=={0:10,8:10}
    assert total['stone-furnace']==32
    assert total['storage-chest']==(4 if bins==BINS else 2)
    def walk(start,goal):
        q=start
        visited=set()
        while q!=goal:
            assert q in belts and q not in visited,(q,goal)
            visited.add(q)
            kind,d,end=belts[q]
            assert kind!='splitter',q
            dx,dy=STEP[d]
            if end=='in':
                choices=((q[0]+dx*i,q[1]+dy*i)for i in range(2,6))
                peer=next((t for t in choices if belts.get(t)==(kind,d,'out')),None)
                assert peer,q
                q=peer
            else:q=q[0]+dx,q[1]+dy
        return visited|{goal}
    assert total['splitter']==0
    for (x,y),d in drills.items():
        walk((x,y+2*STEP[d][1]),(-109,55 if y<80 else 65))
    walk((-64,52),(-109,55))
    assert occupied[-113,52]==(BLEND,'long-handed-inserter',4)
    assert (-111,52) in walk((-64,52),(-112,53))
    walk((-115,52),(-117,57))
    # Direct the pickup away from the ore running immediately below it.
    assert belts[-117,57][1]==12 and (-118,57) not in belts
    assert belts[-110,55]==belts[-110,65]==('transport-belt',4,None)
    assert occupied[-117,59] == (BLEND,'long-handed-inserter',0)
    for y in (58,60):
        assert occupied[-117,y] == (PIT,'transport-belt',4)
    walk((-117,61),(-109,65))
    assert occupied[-80,50]==(BLEND,'long-handed-inserter',4)
    assert occupied[-78,50][1]=='iron-chest'
    walk((-82,50),(-109,55))
    assert not any(n == 'underground-belt' for m,n,_ in occupied.values() if m == BLEND)
    path=walk((-108,60),(-59,60))
    for sign in (-1,1):
        y=60+5*sign
        assert belts[-109,y-sign][1]==(0 if sign<0 else 8)
        assert belts[-109,y+sign][1]==(8 if sign<0 else 0)
        feed=walk((-109,y),(-77,y))
        for x in range(-107,-76,2):
            assert (x,y) in feed and (x,60) in path
            for k in (1,4):
                assert occupied[x,60+k*sign][1:]==('inserter',0 if sign<0 else 8)
            for k in (2,3):assert occupied[x,60+k*sign][1]=='stone-furnace'
        for x in (-72,-69):
            assert (x,60) in path and occupied[x,60+sign][1:]==('inserter',8 if sign<0 else 0)
            if bins!=BINS and x==-69:
                y=60+2*sign
                assert occupied[-71,y][1:]==('inserter',4)
                assert all(occupied[i,y][1:]==('transport-belt',12) for i in (-70,-69))
            else:assert occupied[x,60+2*sign][1]=='storage-chest'
    nominal=total['stone-furnace']*60*cat.entity('stone-furnace')['crafting_speed']/cat.recipe('iron-plate')['energy']
    assert nominal==len(drills)*60*cat.entity('electric-mining-drill')['mining_speed']==600
    print(total)
    print('Covered ore',sum(ore[t] for t in seen),'min/drill',min(amounts))
    print('Both 300/min rows reach the stock bins and starter. 43.2 coal/min at full fire.')


if __name__=='__main__':
    if '--check' not in sys.argv:build()
    check()
    if '--plan' in sys.argv:print(plan())

# Shared stores

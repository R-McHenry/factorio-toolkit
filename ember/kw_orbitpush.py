"""East steel and copper feed two pairs of platform-foundation presses.

Run from ember with PYTHONPATH=C:/fk. This check is read-only. To regenerate
the layout after editing the FK sources, serialize compiled() with FK dumps.
The plan keeps the original launch mall and both landing chains intact.
"""
from collections import Counter, defaultdict
from dataclasses import replace
from functools import lru_cache
from math import dist
from pathlib import Path
import json, re

from fk.api import (Catalog, asks, elaborate, force, judge, read_layout,
                    read_reading, standing_layout)
from fk.circuits.copper import wires_of
from fk.facts import platform
from fk.layout.text import dumps
from fk.planner import plan as parser
from kw_masonry import terrain

CAT=Catalog.load()
STEM='kw_orbitpush'
PRODUCT='space-platform-foundation'
SPOOL='copper-cable'
BELT='transport-belt'
PORT=(310,-22)
POLE=(305,-49)
TAP=(309,-46)
STEP={0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}


def orders(grouped=True):
    ready=('plantBulk','plantAdvanced','plantHeavy') if grouped else (
        'secondOre','alloyCopper','alloy','metalway')
    return '\n'.join([
        '# Take copper and steel off the east trunks for four more foundation presses.',
        '[',
        '  when research rocket-silo and done '+' and done '.join(ready),
        '  deckShop: paste kw_orbitpush.fkp @0,0 ghosts strict',
        '  wire @305,-49 small-electric-pole @309,-46 small-electric-pole copper',
        ']', ''
    ])


def integrated(text):
    if STEM+'.fkp' in text:
        return text
    marker='# Launch services. Existing rows and relays provide power and construction.'
    assert text.count(marker)==1
    return text.replace(marker,orders('plantHeavy:' in text)+marker)


def compiled():
    force(research='none')
    project=elaborate(STEM+'.fk')
    layout=standing_layout(project)
    table=asks(project)
    result=judge(project,layout,table)
    assert result.verdict.complete
    assert not (project.findings or table.findings or result.findings)
    return replace(layout,wires=tuple(wires_of(layout,CAT)))


@lru_cache(None)
def stamp(name):
    if name=='starter':
        return read_reading('history90_layout.json').layout
    return read_layout(name+'.fkp')


def campaign(text,pad):
    plan=integrated(text)
    grouped='plantHeavy:' in plan
    assert plan.count(orders(grouped))==1 and integrated(plan)==plan
    parsed=parser.parse(plan)
    parser.check(parsed)
    parser.check_names(parsed)
    around={}
    grid=defaultdict(set)
    pastes=re.findall(r'^  (?:\w+: )?paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)$',plan,re.M)
    for name,x,y,tail in [('starter',0,0,'')]+pastes:
        if ' on platform-' in tail:
            continue
        l=stamp(name)
        def offset(q):
            return q[0]+int(x),q[1]+int(y)
        for e in l.entities.values():
            i,j=q=offset(l.xy(e))
            if not 300<=i<=333 or not -55<=j<=-10:
                continue
            if name!=STEM:
                assert not {offset(c) for c in l.cells(CAT,e)}&pad,(name,q)
            around[q]=(e.name,l.dir(e) or 0)
        for w in l.wires:
            if w.colour=='copper':
                a,b=[offset(l.xy(l.entities[k])) for k in (w.a,w.b)]
                grid[a].add(b)
                grid[b].add(a)
    for a,b,c,d in re.findall(r'wire @(-?\d+),(-?\d+) [^ ]+ @(-?\d+),(-?\d+) [^ ]+ copper',plan):
        i,j=(int(a),int(b)),(int(c),int(d))
        grid[i].add(j)
        grid[j].add(i)
    for a,b,c,d in re.findall(r'^  (?:\w+: )?decon (-?\d+),(-?\d+),(-?\d+),(-?\d+)$',plan,re.M):
        assert not any(int(a)<=x<=int(c) and int(b)<=y<=int(d) for x,y in pad)
    seen={(12,38)}
    queue=list(seen)
    while queue:
        for q in grid[queue.pop()]-seen:
            seen.add(q)
            queue.append(q)
    assert POLE in seen and TAP in seen
    assert around[PORT][0]=='roboport'
    assert around[POLE][0]=='small-electric-pole' and dist(POLE,TAP)<=7.5
    assert all(around[311,y]==(BELT,8) for y in (-44,-43))
    assert all(around[316,y]==(BELT,8) for y in range(-46,-23))
    return seen


def flow():
    l=stamp(STEM)
    assert dumps(compiled(),CAT)==Path(STEM+'.fkp').read_text()
    assert Path(STEM+'.plan').read_text()==orders()
    _,blocked,_,surveyed=terrain()
    pieces={}
    pad=set()
    hands=set()
    poles=set()
    for e in l.entities.values():
        q=l.xy(e)
        cells=set(l.cells(CAT,e))
        assert not cells&(pad|blocked),q
        pad.update(cells)
        pieces[q]=(e.name,l.dir(e) or 0,dict(e.attrs),cells)
        if e.name=='small-electric-pole':
            poles.add(q)
        if 'inserter' in e.name:
            hands.add(q)
    for w in l.wires:
        assert w.colour=='copper' and dist(l.xy(l.entities[w.a]),l.xy(l.entities[w.b]))<=7.5
    assert {(x//32,y//32) for x,y in pad}<=surveyed
    for name in ('kilnway.plan','kilnway-open.plan'):
        grid=campaign(Path(name).read_text(),pad)
        assert poles<=grid
    radius=CAT.entity('roboport')['logistic_radius']
    for q,(n,d,a,cells) in pieces.items():
        if 'inserter' in n or n.startswith('assembling-machine'):
            assert any(max(abs(x-i),abs(y-j))<=2 for x,y in cells for i,j in poles),q
        if n.endswith('chest') or 'inserter' in n:
            assert max(abs(q[0]-PORT[0]),abs(q[1]-PORT[1]))<radius,q
    def arm(p,start,end):
        n,d,a,_=pieces[p]
        assert n in ('inserter','fast-inserter')
        hands.remove(p)
        dx,dy=STEP[d]
        x,y=p
        assert (x+dx,y+dy) in (pieces[start][3] if start in pieces else {start}),p
        assert (x-dx,y-dy) in pieces[end][3],p
        rule=json.loads(a['logistic_condition'])
        assert a['connect_to_logistic_network']=='true'
        assert (rule['first_signal']['name'],rule['comparator'],rule['constant'])==(PRODUCT,'<',180)
    for y in (-44,-43):
        arm((312,y),(311,y),(313,y))
    assert pieces[313,-44][:2]==(BELT,8) and pieces[313,-43][:2]==(BELT,4)
    for x,ug in ((314,'in'),(318,'out')):
        n,d,a,_=pieces[x,-43]
        assert (n,d,a['ug'])==('underground-belt',4,ug)
    assert all((x,-43) not in pad for x in range(315,318))
    assert all(pieces[x,-43][:2]==(BELT,4) for x in range(319,326))
    assert all(pieces[326,y][:2]==(BELT,8) for y in range(-43,-25))
    for y in (-36,-26):
        assert pieces[323,y][2]['recipe']==SPOOL
        arm((325,y),(326,y),(323,y))
        for side in (-1,1):
            press=(319,y+side*2)
            output=(319,y+side*5)
            assert pieces[press][2]['recipe']==PRODUCT
            assert pieces[output][0]=='passive-provider-chest'
            arm((317,press[1]),(316,press[1]),press)
            arm((321,y+side),(323,y),press)
            arm((319,y+side*4),press,output)
    assert not hands
    print('Both campaigns, power grid, port, copper crossing, local wire, four presses and three bins checked.')
    print(Counter(e.name for e in l.entities.values()))


def bill():
    deck=platform.starter_foundation()
    start=len(deck)
    for tag in ('intake','solar','orbit','guard','drive'):
        layout=stamp('kw_cargo_'+tag)
        cells={p for e in layout.entities.values() for p in layout.cells(CAT,e)}
        extra,_,islands=platform.foundation_pasted(deck,cells)
        assert not islands
        deck=deck|extra
    def ingredient(recipe,item):
        return next(i['amount'] for i in CAT.recipe(recipe)['ingredients'] if i['name']==item)
    def rate(product):
        r=CAT.recipe(product)
        return CAT.entity('assembling-machine-2')['crafting_speed']*60/r['energy']*r['products'][0]['amount']
    launch=ingredient('space-platform-starter-pack',PRODUCT)
    need=len(deck)-start+launch
    assert (launch,need)==(60,668)
    cable=ingredient(PRODUCT,SPOOL)
    steel=ingredient(PRODUCT,'steel-plate')
    assert 2*rate(SPOOL)==4*rate(PRODUCT)*cable
    existing=sum(dict(e.attrs).get('recipe')==PRODUCT
                 for name in ('kw_flightready_foundations','kw_flightready_starter')
                 for e in stamp(name).entities.values())
    assert existing==3
    print(f'{need} foundations including the starter, {need*cable} wire and {need*steel} steel.')
    print(f'New presses draw up to {4*rate(PRODUCT)*steel:g} steel/min and '
          f'{4*rate(PRODUCT)*cable/2:g} copper/min.')
    print(f'Supplied machine time falls from {need/(existing*rate(PRODUCT)):.1f} to '
          f'{need/((existing+4)*rate(PRODUCT)):.1f} minutes at full utilization.')


if __name__=='__main__':
    flow()
    bill()

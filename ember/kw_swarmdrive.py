"""Add battery, motor and frame capacity on the starter site's belts and fluid headers.

Run python -B kw_swarmdrive.py from ember. The checker is entirely offline.
"""
from collections import Counter
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
import re

from fk.api import (Catalog, asks, elaborate, force, judge, place_into, module_effects, read_layout,
                    read_reading, standing_layout)
from fk.layout.text import dumps
from fk.planner import plan as parser
from kw_rim import terrain

STEMS = ('kw_swarmdrive_cell', 'kw_swarmdrive_motor', 'kw_swarmdrive_frames','kw_swarmdrive_relay')
ACID = {(2,-23):('pipe-to-ground',8), (2,-31):('pipe-to-ground',0), (2,-32):('pipe',0)}
AM, CP = 'assembling-machine-2', 'chemical-plant'
MOTOR, FRAME = 'electric-engine-unit', 'flying-robot-frame'


def relay(text):
    """Priority board tap can be applied independently of the other three stamps."""
    fragment = Path('kw_swarmdrive_relay.plan').read_text()
    if fragment in text:
        return text
    assert 'driveRelay:' not in text
    end = re.search(r'^\)\nend ', text, re.M)
    assert end
    return text[:end.start()] + fragment + text[end.start():]


def integrated(text):
    text = relay(text)
    fragment = Path('kw_swarmdrive.plan').read_text()
    if fragment in text:
        return text
    assert 'driveFrames:' not in text, 'Remove a previous drive fragment first'
    end = re.search(r'^\)\nend ', text, re.M)
    assert end, 'Expected the campaign parallel block and end time'
    return text[:end.start()] + fragment + text[end.start():]


def advance(packs, count):
    """Bring the first acid tap forward without duplicating any campus ghosts."""
    early, late = packs['plantWorks'], packs['plantCampus']
    def tap(l):
        return {k:e for k,e in l.entities.items()
                if k.startswith('batteryLine/') and l.xy(e) in ACID}
    moved = tap(late)
    if not moved:
        assert {early.xy(e):(e.name,early.dir(e) or 0) for e in tap(early).values()}==ACID
        return
    assert {late.xy(e):(e.name,late.dir(e) or 0) for e in moved.values()}==ACID
    assert not tap(early) and not any(w.a in moved or w.b in moved for w in late.wires)
    assert 'batteryLine' not in early.insts
    feed = stamp('kw_air12_feed')
    subset = {k:e for k,e in feed.entities.items() if 'batteryLine/'+k in moved}
    feed = replace(feed, entities=subset, wires=())
    early = replace(early, insts={**early.insts, 'batteryLine':late.insts['batteryLine']})
    early = place_into(early,feed,0,0,prefix='batteryLine')
    late = replace(late, entities={k:e for k,e in late.entities.items() if k not in moved})
    assert {early.xy(e):(e.name,early.dir(e) or 0) for e in tap(early).values()}==ACID
    packs.update(plantWorks=early, plantCampus=late)
    count['works']+=len(moved)
    count['campus']-=len(moved)


@lru_cache(None)
def stamp(stem):
    if stem=='starter':
        return read_reading('history90_layout.json').layout
    return read_layout(stem+'.fkp')


def check_districts():
    packs = {'plantWorks':stamp('kw_district_works'), 'plantCampus':stamp('kw_district_campus')}
    def signatures():
        return Counter((l.xy(e),l.dir(e) or 0,e.name,str(e.attrs))
                       for l in packs.values() for e in l.entities.values())
    before = signatures()
    count = Counter(works=len(packs['plantWorks'].entities),campus=len(packs['plantCampus'].entities))
    advance(packs,count)
    advance(packs,count)
    assert before == signatures()
    assert count==Counter(works=len(packs['plantWorks'].entities),campus=len(packs['plantCampus'].entities))


def check_layout(cat):
    chunks, blocked, _ = terrain()
    pads, site = set(), {}
    for stem in ('starter','kw_ordnance_tools','kw_air12_feed','kw_hatchery_join','kw_hatchery_boards',*STEMS):
        l=stamp(stem)
        if stem in STEMS:
            design=elaborate(stem+'.fk')
            layout=standing_layout(design)
            table=asks(design)
            result=judge(design,layout,table)
            assert result.verdict.complete
            assert not [f for f in (*design.findings,*table.findings,*result.findings) if not f.warning]
            assert dumps(layout,cat)==Path(stem+'.fkp').read_text()
        for e in l.entities.values():
            p=l.xy(e)
            tiles=set(l.cells(cat,e))
            if stem in STEMS:
                assert not tiles & (pads|blocked),p
                assert {(x//32,y//32) for x,y in tiles} <= chunks
                pads.update(tiles)
            site[p]=e,l.dir(e) or 0,tiles

    def arm(p,src,dest):
        e,d,tiles=site[p]
        reach={'inserter':1,'long-handed-inserter':2}[e.name]
        dx,dy={0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}[d]
        x,y=p
        assert (x+dx*reach,y+dy*reach) in site[src][2],(p,src)
        assert (x-dx*reach,y-dy*reach) in site[dest][2],(p,dest)

    arm((-35,8),(-35,10),(-35,6))
    for p in [(-35,10),(-35,6)]:
        assert site[p][0].name=='transport-belt' and site[p][1]==4
    e,d,tiles=site[-34,6]
    assert e.name=='splitter' and d==4 and (-34,6) in tiles
    assert dict(e.attrs)['output_priority']=='left'
    assert site[-32,13][0].name=='small-electric-pole'
    assert (35-32)**2+(13-9)**2 <= 7.5**2
    arm((1,-32),(1,-30),(0,-34))
    arm((-1,-31),(-1,-29),(0,-34))
    arm((-2,-34),(0,-34),(-3,-34))
    arm((-26,-17),(-27,-15),(-26,-18))
    arm((-23,-4),(-23,-2),(-23,-5))
    arm((-26,4),(-28,4),(-25,4))
    for p,d in [((1,-30),4),((-1,-29),8),((-23,-5),12),((-25,4),0)]:
        assert site[p][0].name=='transport-belt' and site[p][1]==d,p
    for p in [(-3,-34),(-26,-18)]:
        assert site[p][0].name=='storage-chest'
    # Both new frame outputs join existing lanes heading to the two finishers.
    for x in (-23,-24):
        assert site[x,-5][0].name=='transport-belt' and site[x,-5][1]==12
    for y in range(-4,8):
        assert site[-25,y][0].name=='transport-belt' and site[-25,y][1]==0
    for p in [(-25,-15),(2,-22),(2,-33)]:
        assert site[p][0].name=='pipe'
    for p,pair in ACID.items():
        assert (site[p][0].name,site[p][1])==pair
    for p,r,service,feed in [((0,-34),'battery','sulfuric-acid',(2,-33)),
                             ((-27,-15),MOTOR,'lubricant',(-25,-15))]:
        e,d,_=site[p]
        assert dict(e.attrs)['recipe']==r
        boxes=cat.fluid_boxes(e.name,p,d,recipe=r)
        assert feed in {c.target for b in boxes if b.fluid==service for c in b.conns}
    poles={(-24,-16),(-21,-4),(-26,3),(-3,-33),(0,-32),(-35,9)}
    assert all(site[p][0].name=='small-electric-pole' for p in poles)
    for p in pads & site.keys():
        e,d,tiles=site[p]
        if 'inserter' in e.name or e.name in (AM,CP):
            assert any(max(abs(x-i),abs(y-j))<=2 for i,j in poles for x,y in tiles),p
    return pads


def check_orders(cat, pads):
    for file in ('kilnway.plan','kilnway-open.plan'):
        source=Path(file).read_text()
        text=integrated(source)
        assert integrated(text)==text
        parsed=parser.parse(text)
        parser.check(parsed)
        parser.check_names(parsed)
        surface='\n'.join(line for line in text.splitlines() if ' on platform' not in line)
        orders=re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)',surface)
        assert Counter(stem for stem,_,_ in orders if stem in STEMS)==Counter(STEMS)
        for stem,a,b in [('starter',0,0),*orders]:
            if stem in STEMS:
                assert a==b=='0'
                continue
            l=stamp(stem)
            for e in l.entities.values():
                for x,y in l.cells(cat,e):
                    q=x+int(a),y+int(b)
                    assert q not in pads,(file,stem,q)
        # Check each carry order against the game's item slots and batch size.
        for (x,y),recipe in [((-27,-15),MOTOR),((-23,-2),FRAME),((-28,4),FRAME)]:
            inputs=[a for a in cat.recipe(recipe)['ingredients'] if a['type']=='item']
            rx=rf'carry ([\w-]+) (\d+) in @{x},{y} --slot (\d+)'
            args=re.findall(rx,text)
            assert len(args)==len(inputs)
            for slot,item in enumerate(inputs):
                assert args[slot]==(item['name'],str(item['amount']*7),str(slot))
        print(file,len(pads),'tiles clear, slot loads and native plan checks passed')


def check_capacity(cat):
    from fk.api import ratio
    # Each case is evaluated one stage at a time with its upstream items available.
    # One module name in ratio fills all compatible slots.
    policy=module_effects('speed-module')
    assert (policy['speed'],policy['consumption'],policy.get('productivity',0))==(.2,.5,0)
    assert (cat.entity(AM)['module_slots'],cat.entity(CP)['module_slots'])==(2,3)
    base=0
    for label,counts,mods,expected in [('standing',(1,2,4),None,7.5),
                                       ('full speed 1',(1,2,4),'speed-module',12),
                                       ('physical',(2,3,6),None,13.5)]:
        rates=[]
        active=drain=slots=0
        for n,m,r in zip(counts,(CP,AM,AM),('battery',MOTOR,FRAME)):
            raw=[a['name'] for a in cat.recipe(r)['ingredients']]
            result=ratio(r,1,machines={r:m},modules=mods,raw=raw)
            assert not result.findings and len(result.rows)==1
            rates.append(round(60*n/result.rows[0].count,4))
            row=cat.entity(m)
            energy=row['energy']
            k=row['module_slots'] if mods else 0
            slots+=n*k
            active+=n*energy['usage_w']*(1+k*policy['consumption'])
            drain+=n*energy['drain_w']
        if not base:
            base=active
        assert min(rates[0]/2,rates[1],rates[2])==expected
        print(label,'battery, motor, frame per min',rates,'=>',expected,
              'frames/min, modules',slots,'incremental active kW',(active-base)/1000,
              'total machine drain kW',drain/1000)


def check():
    force(research='none')
    cat=Catalog.load()
    check_districts()
    pads=check_layout(cat)
    check_capacity(cat)
    check_orders(cat,pads)


if __name__=='__main__':
    check()

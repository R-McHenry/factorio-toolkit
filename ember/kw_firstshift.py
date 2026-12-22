"""Issue the two stocked long arms and their bin before opening the other shops.

The native FK sources name the actual transport nets in each issued stamp.
The reference plan retains the original three layouts. Regeneration derives
their partition and checks every site, orientation, setting and wire.
"""
from collections import Counter
from pathlib import Path
import sys
from fk.api import Catalog, read_layout, read_reading
from kw_westbelts import compile_site

FIRST='kw_firstshift_iron'
DIRECT='kw_doublehand'
CUTS=(
    ('sideLanes','kw_sprint_bypass','kw_sprint_north'),
    ('foundryArms','kw_foundryarms_link','kw_foundryarms_iron'),
    ('robotBoards','kw_twintap','kw_twintap_run'),
)


def split():
    rows={n:[] for n in (FIRST,DIRECT,*(new for _,_,new in CUTS))}
    for tag,original,rest in CUTS:
        for line in Path(original+'.ent').read_text().splitlines():
            if not line.strip():continue
            name,pos,*tail=line.split()
            x,y=map(int,pos.split(','))
            target=rest
            if tag=='sideLanes' and x < -30:target=FIRST
            if tag=='foundryArms' and name=='long-handed-inserter':
                if y==43:
                    target=DIRECT
                    line=line.replace(pos,f'{x+8},0',1)
                else:target=FIRST
            if tag=='robotBoards' and name=='storage-chest':
                assert (x,y)==(0,3)
                target=DIRECT
                line=line.replace(pos,'0,0',1)
            rows[target].append(line)
    return {s:'\n'.join(parts)+'\n' for s,parts in rows.items()}


def signatures(layout):
    return Counter((layout.xy(e),layout.dir(e) or 0,e.name,repr(sorted(e.attrs)))
                   for e in layout.entities.values())


def joins(l):
    return Counter((w.colour,tuple(sorted((l.xy(l.entities[w.a]),l.xy(l.entities[w.b])))))
                   for w in l.wires)


def partition(build=False):
    cat=Catalog.load()
    sites={}
    for name,body in split().items():
        file=Path(name+'.ent')
        if build:file.write_text(body,encoding='utf8')
        assert file.read_text()==body,file
        sites[name]=compile_site(cat,build,name)
    old=[read_layout(stem+'.fkp') for _,stem,_ in CUTS]
    for measure in (signatures,joins):
        expected=sum(map(measure,old),Counter())
        actual=sum(map(measure,sites.values()),Counter())
        assert expected==actual,(expected-actual,actual-expected)
    exchange=sites[DIRECT]
    assert {exchange.xy(e):e.name for e in exchange.entities.values()}=={
        (-10,43):'long-handed-inserter',(-9,43):'long-handed-inserter',(-8,43):'storage-chest'}
    starter=read_reading('history90_layout.json').layout
    occupied={p for e in starter.entities.values() for p in starter.cells(cat,e)}
    for l in (exchange,sites[FIRST],read_layout('kw_portworks.fkp')):
        assert not occupied.intersection(p for e in l.entities.values() for p in l.cells(cat,e))
    # The six east sulfur taps go back on precisely their starting cells.
    restored=compile_site(cat,build,'kw_borrow')
    taps={(x,-12) for x in range(42,58,3)}
    donors=starter.with_entities(remove=[k for k,e in starter.entities.items() if starter.xy(e) not in taps])
    assert len(donors.entities)==6 and signatures(donors)==signatures(restored)
    arms=[starter.xy(e) for e in starter.entities.values()
          if e.name=='long-handed-inserter' and starter.xy(e)[1]==-12]
    assert len(arms)==12 and len(set(arms)-taps)==6
    radius=cat.entity('roboport')['construction_radius']
    hubs=[starter.xy(e) for e in starter.entities.values() if e.name=='roboport']
    assert all(any(max(abs(x-u),abs(y-v))<=radius for u,v in hubs) for x,y in taps)
    print('Six sulfur taps in construction range, exact original sites and settings restored.')
    print('First shift verified. Two long arms and one shared bin first, then',
          sum(len(l.entities) for l in sites.values())-3,'sites. All original settings and wires preserved.')


def orders(expect,plan):
    partition()
    for label,stem in (('armExchange',DIRECT),('firstShift',FIRST)):
        command=f'{label}: paste {stem}.fkp @0,0 ghosts strict'
        assert plan.count(command)==1
        expect[command]+=1
    for x in range(42,58,3):
        assert plan.count(f'freeTap{x}: decon {x},-12,{x},-12')==1
        assert plan.index(f'built freeTap{x}')<plan.index('scienceTaps: paste kw_borrow.fkp')
    assert 'when built millClear and (built firstShift or time >= 91m10s)' in plan
    assert plan.index('armExchange: paste') < plan.index('firstShift: paste')
    assert plan.index('decon -14,-18,-14,-18') < plan.index('armExchange: paste')
    for tag,old,new in CUTS:
        original=f'{tag}: paste {old}.fkp @0,0 ghosts strict'
        assert expect.pop(original)==1
        expect[original.replace(old,new)]+=1


if __name__=='__main__':partition('--build' in sys.argv)

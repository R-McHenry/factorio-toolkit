"""Give engines two independent outlets while preserving the starter lab line.

Steel arrives from the west. The first engine serves the robot provider,
the second feeds science, and the third can send engines to either outlet.
The six starter machines alternate robot and chemical science work.
Run python -B kw_blueboost.py to check both plans, before or after integration.
"""
from dataclasses import replace
from math import dist
from pathlib import Path
import json
import re

from fk.api import Catalog, read_layout, read_reading
from fk.judge import carriers, lanes
from fk.planner import plan as parser
from kw_masonry import terrain
from kw_westbelts import compile_site

NAME='kw_blueboost'
ROBOT=(-43,-31,-25,-19)
SHARED=(-37,)
SCIENCE=(-40,-34,-28,-22,-16)
BIN=(-16,10)
ARM=(-18,10)
ORDER="""# Five pickups send engines over the science belt to the robot provider.
# The first and third are upstream of the starter machines.
[
  at 103m
  when done hatchery
  motorQueue: paste kw_blueboost.fkp @0,0 ghosts strict
  wire @-16,10 passive-provider-chest @-18,13 long-handed-inserter red
  wire @-18,13 long-handed-inserter @-24,13 long-handed-inserter red
  wire @-24,13 long-handed-inserter @-30,13 long-handed-inserter red
  wire @-30,13 long-handed-inserter @-36,13 long-handed-inserter red
  wire @-36,13 long-handed-inserter @-42,13 long-handed-inserter red
  # Keep the original output while the lifts build.
  when built motorQueue and built steelLift and done restore
  decon -31,13,-31,13
  decon -25,13,-25,13
  decon -19,13,-19,13
  # Keep the old pickup until the hatchery is online or engines are in stock.
  when built hatchery or have engine-unit >= 3
  decon -16,11,-16,11
]
[
  # Give the first engine to the robots. The third can also serve science.
  when built westMotors and built motorQueue and built steelLift
  decon -43,13,-43,13
]
"""
PRIME="""# One small batch to the two furthest science engines and two robot
# engines while the western lift comes up. Leave a port's steel in reserve.
on motorSteel repeat 60s when time >= 110m and made roboport >= 2 and free steel-plate >= 57 and flow engine-unit < 0.35/s and (robots construction < 850 or flow chemical-science-pack < 0.32/s) do [
  carry steel-plate 3 in @-16,15
  carry steel-plate 3 in @-19,15
  carry steel-plate 3 in @-22,15
  carry steel-plate 3 in @-25,15
]
"""


PAIRS=tuple(range(-34,-49,-2))


def paired_steel():
    """Rescue every blocked iron output independently until its belt takes over.

    The mixed opening left 593 iron plates on six idle machines at 123m50.
    Each dispatch releases 50 plates and orders 40 at its paired steel oven.
    The remaining ten plates stay in circulation for missing inserters.
    """
    seed=['# When the transfer arms lag, lift full iron output into its own steel oven.']
    for i,x in enumerate(PAIRS):
        seed.extend([
            f'on pairedIron{-x} repeat 150s when time >= {98+i//4}m{15*(i%4):02d}s and done bank and finished @{x},53 >= 60 and finished @{x},48 < 10 do [',
            f'  carry iron-plate 50 out @{x},53',
            f'  carry iron-plate 40 in @{x},48 --inventory crafter_input',
            ']',
        ])
    return '\n'.join(seed)+'\n'


def integrated(text):
    if ORDER in text:
        return text
    if f'motorQueue: paste {NAME}.fkp' in text:
        i=text.index('# Three long arms send engines over the working blue belt.')
        j=text.index('\n]\n',i)+3
        return text[:i]+ORDER+text[j:]
    i=text.index('# Keep a direct engine route into the twelve blue machines.')
    j=text.index('\n]\n',i)+3
    assert 'motorQueue: paste kw_motorsupply_split.fkp' in text[i:j]
    text=text[:i]+ORDER+text[j:]
    for x in PAIRS:
        for y in (48,53):
            cmd=f'  carry coal 20 in @{x},{y}'
            text=text.replace(cmd+'\n',cmd+' --inventory fuel\n')
    i=text.index('on motorSteel repeat ')
    j=text.index('\n]\n',i)+3
    return text[:i]+PRIME+paired_steel()+text[j:]


def adapt_checker(source):
    """Update the steel check to accept the independent engine return, once."""
    source=source.replace("\n    assert (-50,63) not in cells\n    belt(-51,62,W)", """
    if 'steelExport: paste kw_steelexport.fkp' in text:
        entity(-50,63,'inserter',W)
        assert cells[-49,63][0]=='storage-chest'
    else:
        assert (-50,63) not in cells
    belt(-51,62,W)""")
    if "if direct:" in source and "kw_blueboost" in source:
        return source
    source=source.replace('    assert ORDERS in text and upgrades() in text',
            """    direct='motorQueue: paste kw_blueboost.fkp' in text
    if direct:
        from kw_blueboost import ORDER
        assert ORDERS.split('# Keep a direct engine route')[0]+ORDER in text
        stamps={k:v for k,v in stamps.items() if k!=SPLIT}
    else:
        assert ORDERS in text
    assert upgrades() in text""")
    source=source.replace('    for x in (-20,-19,-15):','    for x in (() if direct else (-20,-19,-15)):')
    a=source.index('    row(-43,-21,12,E)')
    b=source.index('    col(-14,11,12,N)',a)
    return source[:a]+"""    if direct:
        row(-43,-15,12,E)
        for x in (-30,-24,-18):entity(x,13,'long-handed-inserter',S)
        row(-30,-21,11,E)
        row(-19,-18,11,W)
        belt(-20,11,N)
        belt(-20,10,E)
        entity(-18,10,'long-handed-inserter',W)
        assert cells[-16,10][0]=='passive-provider-chest'
    else:
"""+''.join('    '+l for l in source[a:b].splitlines(True))+source[b:]


def paths(base,cat,rows):
    # Build a real FK lane graph through the old lab belt and the new branch.
    at={q:f'joined/{q[0]}_{q[1]}' for q in rows}
    ents={k:base.entity(k,rows[q][0],*q,rows[q][1],rows[q][2]) for q,k in at.items()}
    graph=lanes.build(carriers.graph(replace(base,entities=ents,wires=()),cat),cat)
    def targets(q,item):
        return {k for k,_ in lanes.reach(graph,[v for v in graph.nodes if v[0]==at[q]],items=(item,))}
    blue={at[x,-10] for x in range(25,59,3)}
    assert sorted(ROBOT+SHARED+SCIENCE)==list(range(-43,-15,3))
    for x in ROBOT+SHARED+SCIENCE:
        assert rows[x,15][2]['recipe']=='engine-unit'
        goals=targets((x,15),'engine-unit')
        if x in ROBOT:
            assert at[BIN] in goals and goals.isdisjoint(blue),x
        elif x in SHARED:
            assert at[BIN] in goals and blue<=goals,x
        else:
            assert blue<=goals and at[BIN] not in goals,x
    assert at[BIN] in targets((-21,10),'electronic-circuit')
    labs={y:{at[x,y] for x in range(12,45,4)} for y in (-4,2)}
    for x in range(25,59,3):
        assert rows[x,-10][2]['recipe']=='chemical-science-pack'
        delivered=targets((x,-10),'chemical-science-pack')
        assert labs[-4 if x<46 else 2]&delivered,x


def verify(text,cat,site):
    text=integrated(text)
    assert integrated(text)==text and ORDER in text and PRIME in text
    p=parser.parse(text)
    parser.check(p)
    parser.check_names(p)
    assert text.count('motorQueue: paste ')==1 and 'motorWestCut' not in text
    assert 'turn @-14,11 transport-belt N' in text
    assert text.count(paired_steel())==1
    bank=read_layout('kw_scholar_steel.fkp')
    sources={bank.xy(e):e.name for e in bank.entities.values()}
    assert 'bank: paste kw_scholar_steel.fkp @0,0' in text
    for x in PAIRS:
        assert sources[x,48]==sources[x,53]=='stone-furnace'
        assert all(sources[x,y]=='inserter' for y in (46,49,51,54))
        assert f'carry coal 20 in @{x},48 --inventory fuel' in text
    pads={q for e in site.entities.values() for q in site.cells(cat,e)}
    _,blocked,_,chunks=terrain()
    assert len(pads)==30 and not pads&blocked
    assert all((x//32,y//32) in chunks for x,y in pads)
    rows={}
    def add(l,dx=0,dy=0):
        for e in l.entities.values():
            x,y=l.xy(e)
            q=(x+dx,y+dy)
            if not (-45<=q[0]<=70 and -23<=q[1]<=21):continue
            if l is not site:
                assert not pads&{(a+dx,b+dy) for a,b in l.cells(cat,e)},q
            rows[q]=e.name,l.dir(e) or 0,dict(e.attrs)
    add(read_reading('history90_layout.json').layout)
    for n,x,y,tail in re.findall(r'^  (?:\w+: )?paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)$',text,re.M):
        if 'on platform' not in tail:
            add(site if n==NAME else read_layout(n+'.fkp'),int(x),int(y))
    for box in re.findall(r'^  (?:\w+: )?decon (-?\d+,-?\d+,-?\d+,-?\d+)',text,re.M):
        a,b,c,d=map(int,box.split(','))
        assert not any(a<=x<=c and b<=y<=d for x,y in pads)
    assert rows[BIN][0]=='passive-provider-chest'
    assert rows[ARM][:2]==('long-handed-inserter',12)
    assert rows[-20,10][:2]==('transport-belt',4)
    assert all(rows[x,12][:2]==('transport-belt',4) for x in range(-43,-14))
    assert rows[-14,12][:2]==('transport-belt',0)
    rows[-14,11]=('transport-belt',0,{})
    prev=BIN
    assert all(rows[x,11][:2]==('transport-belt',4) for x in range(-42,-20))
    for x in sorted(ROBOT+SHARED,reverse=True):
        q=(x+1,13)
        n,d,a=rows[q]
        assert (n,d)==('long-handed-inserter',8) and a['circuit_enabled']=='true'
        assert json.loads(a['circuit_condition'])==dict(comparator='<',constant=10,first_signal=dict(name='engine-unit',type='item'))
        assert dist(prev,q)<=6
        source=rows[prev][0]
        assert f'wire @{prev[0]},{prev[1]} {source} @{q[0]},{q[1]} {n} red' in ORDER
        assert rows[x-1,13][0]=='small-electric-pole'
        prev=q
        assert rows[x,13][:2]==('inserter',8)
        cut=f'decon {x},13,{x},13'
        if x in ROBOT:
            assert text.count(cut)==1
            rows.pop((x,13))
        else:
            assert cut not in text
    assert rows.pop((-16,11))[:2]==('inserter',8)
    paths(site,cat,rows)


def check():
    cat=Catalog.load()
    site=compile_site(cat,False,NAME)
    for path in ('kilnway-open.plan','kilnway.plan'):
        verify(Path(path).read_text(),cat,site)
        print(path,'Eight paired steel bridges, four robot, five blue and one shared outlet, all twelve chemical assemblers, lab reach, provider and control checked.')


if __name__=='__main__':
    check()

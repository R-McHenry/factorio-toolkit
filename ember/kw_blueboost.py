"""Give engines two independent outlets while preserving the starter lab line.

Five lifts can supply the robot workshop. Six engines feed science and one
of those can also supply the robots. The northern belt stops taking engines
when the provider holds ten.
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
ROBOT=(-43,-37,-31,-25,-19)
SCIENCE=(-40,-37,-34,-28,-22,-16)
BIN=(-16,10)
ARM=(-18,10)
ORDER="""# Five pickups send engines over the science belt to the robot provider.
# The first and third are upstream of the starter machines.
[
  at 95m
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
PRIME="""# Keep 45 plates for the next port and request up to three per press.
on motorSteel repeat 60s when time >= 110m and done westMotors and made roboport >= 2 and free steel-plate >= 63 and flow engine-unit < 0.35/s and (robots construction < 850 or flow chemical-science-pack < 0.32/s) do game --file kw_restock.lua engine-unit steel-plate 3 -43,15 -40,15 -37,15 -34,15 -31,15 -28,15
# Both presses feed the same mixed belt. Each engine needs two plates
# for its gear and two more for pipes. Maintain up to 24 sets a minute.
on motorParts repeat 60s when time >= 102m and flow engine-unit < 24/min and (robots construction < 850 or flow chemical-science-pack < 20/min) do [
  game --file kw_restock.lua iron-gear-wheel iron-plate 48 -10,20
  game --file kw_restock.lua pipe iron-plate 48 -10,16
]
"""


PAIRS=tuple(range(-34,-49,-2))


def paired_steel():
    """Rescue every blocked iron output independently until its belt takes over.

    The mixed opening left 593 iron plates on six idle machines at 123m50.
    Each dispatch releases 50 plates and orders 20 at its paired steel oven.
    The remaining thirty plates stay in circulation for presses and inserters.
    """
    seed=['# When the transfer arms lag, lift full iron output into its own steel oven.']
    for i,x in enumerate(PAIRS):
        seed.extend([
            f'on pairedIron{-x} repeat 360s when time < 128m and time >= {98+i//4}m{15*(i%4):02d}s and done bank and finished @{x},53 >= 60 and finished @{x},48 < 10 do [',
            f'  carry iron-plate 50 out @{x},53',
            f'  carry iron-plate 20 in @{x},48 --inventory crafter_input',
            ']',
        ])
    return '\n'.join(seed)+'\n'


def integrated(text):
    if f'motorQueue: paste {NAME}.fkp' in text:
        return text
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
    source=source.replace("    assert (-50,63) not in cells\n    belt(-51,62,W)", """    if 'steelExport: paste kw_steelexport.fkp' in text:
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
    for x in sorted(set(ROBOT+SCIENCE)):
        assert rows[x,15][2]['recipe']=='engine-unit'
        goals=targets((x,15),'engine-unit')
        assert (at[BIN] in goals)==(x in ROBOT),x
        assert (blue<=goals if x in SCIENCE else goals.isdisjoint(blue)),x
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
    for x in reversed(ROBOT):
        q=(x+1,13)
        n,d,a=rows[q]
        assert (n,d)==('long-handed-inserter',8) and a['circuit_enabled']=='true'
        assert json.loads(a['circuit_condition'])==dict(comparator='<',constant=10,first_signal=dict(name='engine-unit',type='item'))
        assert dist(prev,q)<=6
        assert rows[x-1,13][0]=='small-electric-pole'
        prev=q
        assert rows[x,13][:2]==('inserter',8)
        if x not in SCIENCE:
            assert f'decon {x},13,{x},13' in text
            rows.pop((x,13))
        else:
            assert f'decon {x},13,{x},13' not in text
    assert rows.pop((-16,11))[:2]==('inserter',8)
    paths(site,cat,rows)


def check():
    cat=Catalog.load()
    site=compile_site(cat,False,NAME)
    for path in ('kilnway-open.plan','kilnway.plan'):
        verify(Path(path).read_text(),cat,site)
        print(path,'Eight paired steel bridges, five robot and six blue outlets, all twelve chemical assemblers, lab reach, provider and control checked.')


if __name__=='__main__':
    check()

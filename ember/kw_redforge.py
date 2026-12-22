"""Two direct copper lifts over the iron feed to four more red assemblers.

Run offline with PYTHONPATH=C:/fk python -B kw_redforge.py from ember.
"""
from collections import Counter
from dataclasses import replace
from pathlib import Path
import re

from fk.api import force
from fk.circuits.copper import wires_of
from fk.judge import carriers, lanes
from fk.layout.text import dumps
from fk.planner import plan as parser
from kw_masonry import terrain
from kw_presslift import CAT, stamp

SOURCE='kw_redpower_bank'


def reroute(shop):
    """Replace six tunnel ends with two copper lifts and an iron bend."""
    if not any(e.name=='underground-belt' for e in shop.entities.values()):
        assert {(43,-31),(54,-31)}<={shop.xy(e) for e in shop.entities.values() if e.name=='long-handed-inserter'}
        return shop
    old={shop.xy(e):e for e in shop.entities.values()}
    clear={(43,-32),(43,-28),(54,-32),(54,-28),(54,-33)}
    clear.update((x,-31) for x in range(45,55) if (x,-31) in old)
    assert sum(old[p].name=='underground-belt' for p in clear)==6
    add=[]
    def put(x,y,d=4,n='transport-belt'):
        assert (x,y) in clear or (x,y) not in old
        key=f'shop/bank/lift_{len(add)}'
        add.append(shop.entity(key,n,x,y,d,{}))
    # Walk iron above the two gas pipes and under the eastern arm.
    put(45,-31,0)
    put(45,-32,0)
    for x in range(45,53):put(x,-33)
    put(53,-33,8)
    put(53,-32)
    put(54,-32)
    put(55,-32,8)
    # Turn this copper end away from iron at y=-32. The long arm picks
    # up on the bend and the two short belts buffer its drop for the loom.
    put(54,-33)
    put(43,-32,0,'small-electric-pole')
    for x in (43,54):
        put(x,-31,0,'long-handed-inserter')
        put(x,-29,8)
        put(x,-28,8)
    result=shop.with_entities(remove={old[q].key for q in clear},add=add)
    return replace(result,wires=tuple(wires_of(result,CAT)))


def bank():
    from kw_redpower import bank as original
    return original()

TIE='  wire @-15,-29 small-electric-pole @-12,-30 small-electric-pole copper\n'
WIRE='  wire @-12,-30 small-electric-pole @-12,-34 small-electric-pole copper\n'
OLDGATE='  when (built machineFeed and built gray) or time >= 110m\n  portChips:'
NEWGATE=OLDGATE.replace('110m','105m')
FILL='  when done portChips\n  carry iron-plate 72 in @39,-27'
PICKUP='# Keep the new red assemblers producing while the network bin is a ghost.\n'+''.join(
    f'on redPickup{x} repeat 30s when time >= 108m and time < 145m and done portChips and '
    f'finished @{x},-23 >= 2 and free advanced-circuit < 45 do carry advanced-circuit 3 out @{x},-23\n'
    for x in (39,47,50,58))


def integrated(text):
    if WIRE not in text:
        assert text.count(TIE)==1 and 'redSpur: paste kw_redstock_iron.fkp' in text
        text=text.replace(TIE,TIE+WIRE)
    if 'on redPickup39 ' in text:
        return text
    src='portChips: paste '+SOURCE+'.fkp'
    assert text.count(src)==text.count(OLDGATE)==text.count(FILL)==1
    text=text.replace(OLDGATE,NEWGATE)
    text=text.replace(FILL,'  at 110m\n'+FILL)
    mark=text.rindex('\n)\nend ')
    return text[:mark]+'\n'+PICKUP+text[mark:]


def topology(rows):
    base=stamp(SOURCE)
    at={q:f'joined/{q[0]}_{q[1]}' for q in rows}
    ents={k:base.entity(k,rows[q][0],*q,rows[q][1],rows[q][2]) for q,k in at.items()}
    l=replace(base,entities=ents,wires=())
    g=lanes.build(carriers.graph(l,CAT),CAT)
    def targets(p,item):
        starts=[i for i in g.nodes if i[0]==at[p]]
        return {k for k,_ in lanes.reach(g,starts,items=(item,))}
    copper=targets((-46,-28),'copper-plate')
    iron=targets((-33,-26),'iron-plate')
    for p in [(-20,-35),(-16,-35),(-12,-35),(-8,-35),(12,-30)]:
        assert at[p] in iron,p
    plastic=targets((36,-20),'plastic-bar')
    assert at[54,-32] in iron and at[54,-32] not in copper
    assert at[43,-30] in iron and at[43,-30] not in copper
    assert at[54,-33] in copper and at[54,-33] not in iron
    for loom,pair in [(20,(16,24)),(32,(28,36)),(43,(39,47)),(54,(50,58))]:
        assert at[loom,-25] in copper
        cable=targets((loom,-25),'copper-cable')
        for x in pair:
            assert at[x,-27] in iron and at[x,-27] in cable,(x,'green')
            assert at[x,-23] in cable and at[x,-23] in targets((x,-27),'electronic-circuit')
            if x>=39:assert at[x,-23] in plastic
            assert at[50 if x>=39 else 35,-19] in targets((x,-23),'advanced-circuit')
    assert at[40,-10] in targets((35,-17),'advanced-circuit')
    assert at[47,-30] in targets((58,-30),'iron-plate')


def verify(path):
    text=integrated(Path(path).read_text())
    assert integrated(text)==text and text.count(PICKUP)==1
    plan=parser.parse(text)
    parser.check(plan)
    parser.check_names(plan)
    chosen=SOURCE
    l=stamp(chosen)
    _,blocked,_,chunks=terrain()
    pads={q for e in l.entities.values() for q in l.cells(CAT,e)}
    assert not pads&blocked
    assert len(pads)==sum(len(list(l.cells(CAT,e))) for e in l.entities.values())
    for x,y in pads:
        assert (x//32,y//32) in chunks
    rows={}
    pastes=re.findall(r'^  (?:\w+: )?paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)$',text,re.M)
    for name,a,b,tail in [('starter',0,0,'')]+pastes:
        if 'on platform' in tail:continue
        site=stamp(name)
        for e in site.entities.values():
            x,y=site.xy(e)
            q=x+int(a),y+int(b)
            if not (-50<=q[0]<=68 and -42<=q[1]<=10):continue
            if name!=chosen:
                assert not pads&{(i+int(a),j+int(b))for i,j in site.cells(CAT,e)},(name,q)
            rows[q]=e.name,site.dir(e) or 0,dict(e.attrs)
    for box in re.findall(r'^  (?:\w+: )?decon (-?\d+,-?\d+,-?\d+,-?\d+)',text,re.M):
        a,b,c,d=map(int,box.split(','))
        assert not any(a<=x<=c and b<=y<=d for x,y in pads)
    assert rows[37,-29][0]=='small-electric-pole'
    assert WIRE in text
    spur=stamp('kw_redstock_iron')
    assert rows[-12,-30][0]=='small-electric-pole'
    a,b=(-19,-35),(-12,-34)
    assert any({spur.xy(spur.entities[k]) for k in (w.a,w.b)}=={a,b} for w in spur.wires)
    for p in (a,b):
        assert rows[p][0]=='small-electric-pole'
    for x in (-18,-10):
        assert rows[x,-35][:2]==('long-handed-inserter',12)
        assert any(max(abs(x-i),abs(-35-j))<=2 for i,j in (a,b))
    live={(40,-29)}
    for _ in l.wires:
        for w in l.wires:
            p={l.xy(l.entities[k]) for k in (w.a,w.b)}
            if p&live:live.update(p)
    for e in l.entities.values():
        if 'inserter' in e.name or e.name.startswith('assembling-machine'):
            assert any(max(abs(x-i),abs(y-j))<=2 for x,y in l.cells(CAT,e) for i,j in live),l.xy(e)
    topology(rows)
    print(path,'checked entrances, both chip banks, both bins, science and electrical supply.')


def check():
    force(research='none')
    l=bank()
    assert dumps(l,CAT)==Path(SOURCE+'.fkp').read_text()
    bill=Counter(e.name for e in l.entities.values())
    assert not bill['underground-belt']
    for path in ('kilnway-open.plan','kilnway.plan'):
        verify(path)
    print('Red bank',dict(bill))


if __name__=='__main__':
    check()

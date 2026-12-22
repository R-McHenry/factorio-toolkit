"""Supply both red circuit banks from surplus in the swarm.

Each bank has four AM2s and can make 30 red circuits/minute. A delivery
of 120 electronic circuits covers two minutes of full production.
The reference orders retain the four-machine supplement.
Run from ember with PYTHONPATH=C:/fk python -B kw_redrun.py.
"""
from dataclasses import replace
from pathlib import Path
import re
from fk.api import force
from fk.judge import carriers, lanes
from fk.planner import plan as parser
from kw_presslift import CAT, stamp

BANK='kw_redpower_bank'
OLD_GATE='  when (built machineFeed and built gray) or time >= 117m\n  portChips:'
GATE=OLD_GATE.replace('117m','105m')
COPPER='  when made steel-furnace >= 32\n  upgrade @-70,5 '
NEW_COPPER='  at 110m\n  when made steel-furnace >= 5 and finished @-70,5 >= 1 and finished @-68,5 >= 1\n  upgrade @-70,5 '
# Keep the single 72-plate fill on deployment and the normal iron belt.
# The old plans also queued two full passes, including idle machines.
SECOND=re.compile(r'\[\n  when done portChips\n  at 114m\n(?:  carry iron-plate [^\n]+\n)+  at 122m\n(?:  carry iron-plate [^\n]+\n)+\]\n')
ORDERS="""# Supply the live chip presses directly from surplus western boards.
# Thirty-six red crafts use 72 boards. Leave at least 16 for the mall.
on redRunGreen repeat 120s when time >= 113m and time < 185m and have advanced-circuit < 90 and free electronic-circuit >= 88 and flow advanced-circuit < 0.48/s do [
  carry electronic-circuit 18 in @28,-23 --slot 2
  carry electronic-circuit 18 in @36,-23 --slot 2
  carry electronic-circuit 18 in @16,-23 --slot 2
  carry electronic-circuit 18 in @24,-23 --slot 2
]
# Leave the pole press its normal cable allocation and draw down only
# the excess. These transfers leave both existing blue science paths live.
on redRunWire repeat 120s when time >= 115m and time < 185m and have advanced-circuit < 90 and free copper-cable >= 186 and flow advanced-circuit < 0.48/s do [
  carry copper-cable 24 in @28,-23 --slot 1
  carry copper-cable 24 in @36,-23 --slot 1
  carry copper-cable 24 in @16,-23 --slot 1
  carry copper-cable 24 in @24,-23 --slot 1
]
# Boost the remote cable press first when the red rate drops below
# 21/min. Once the first pairs run well, use that copper for the new bank.
on redRunPlate repeat 120s when time >= 113m and time < 185m and have advanced-circuit < 90 and free copper-plate >= 52 and flow advanced-circuit < 0.35/s do carry copper-plate 40 in @32,-25
on redRunBank repeat 120s when time >= 115m and time < 185m and done portChips and have advanced-circuit < 90 and free copper-plate >= 52 and flow advanced-circuit >= 0.35/s do carry copper-plate 40 in @43,-25
"""


SUPPLY="""# Feed each red bank from its own greens and use idle workshop stock
# when red demand outruns the belts. Leave 120 boards after each trip.
on redRunGreen repeat 120s when time >= 113m and have advanced-circuit < 180 and free electronic-circuit >= 240 and flow advanced-circuit < 1/s do [
  carry electronic-circuit 30 in @28,-23 --slot 2
  carry electronic-circuit 30 in @36,-23 --slot 2
  carry electronic-circuit 30 in @16,-23 --slot 2
  carry electronic-circuit 30 in @24,-23 --slot 2
]
on redRunExtension repeat 120s when done portChips and have advanced-circuit < 180 and free electronic-circuit >= 240 and flow advanced-circuit < 1/s do [
  carry electronic-circuit 30 in @39,-23 --slot 2
  carry electronic-circuit 30 in @47,-23 --slot 2
  carry electronic-circuit 30 in @50,-23 --slot 2
  carry electronic-circuit 30 in @58,-23 --slot 2
]
# Leave the pole press its normal cable allocation and draw down only
# the excess. These transfers leave both existing blue science paths live.
on redRunWire repeat 120s when time >= 115m and have advanced-circuit < 90 and free copper-cable >= 186 and flow advanced-circuit < 0.48/s do [
  carry copper-cable 24 in @28,-23 --slot 1
  carry copper-cable 24 in @36,-23 --slot 1
  carry copper-cable 24 in @16,-23 --slot 1
  carry copper-cable 24 in @24,-23 --slot 1
]
# Boost the remote cable press first when the red rate drops below
# 21/min. Once the first pairs run well, use that copper for the new bank.
on redRunPlate repeat 120s when time >= 113m and have advanced-circuit < 90 and free copper-plate >= 52 and flow advanced-circuit < 0.35/s do carry copper-plate 40 in @32,-25
on redRunBank repeat 120s when time >= 115m and done portChips and have advanced-circuit < 90 and free copper-plate >= 52 and flow advanced-circuit >= 0.35/s do carry copper-plate 40 in @43,-25
"""


def integrated(text):
    if 'on redRunGreen ' in text:
        return text
    assert text.count(OLD_GATE)==text.count(COPPER)==1
    found=SECOND.findall(text)
    assert len(found)==1
    old=found[0]
    # Retain the separate 114m delivery for the engine pipes on the open plan.
    keep=''.join(s for s in old.splitlines(keepends=True) if ' in @-10,16' in s)
    extra='[\n  at 114m\n'+keep+']\n' if keep else ''
    return text.replace(OLD_GATE,GATE).replace(COPPER,NEW_COPPER).replace(old,extra+ORDERS)


def verify(path):
    text=integrated(Path(path).read_text())
    orders=SUPPLY if path=='kilnway-open.plan' else ORDERS
    assert integrated(text)==text and text.count(orders)==1
    if orders==SUPPLY:
        assert 'time <' not in orders
        assert orders.count('free electronic-circuit >= 240')==2
        points=re.findall(r'carry electronic-circuit 30 in @(\d+),-23 --slot 2',orders)
        assert sorted(map(int,points))==[16,24,28,36,39,47,50,58]
        assert CAT.recipe('advanced-circuit')['ingredients'][2]['name']=='electronic-circuit'
    gate='  when done machineFeed and ((built machineFeed and built gray) or time >= 105m)\n  portChips:' if orders==SUPPLY else GATE
    assert text.count(gate)==text.count(NEW_COPPER)==1
    assert text.count('  when done portChips\n  carry iron-plate 72 in @39,-27')==1
    plan=parser.parse(text)
    parser.check(plan)
    parser.check_names(plan)
    rows={}
    pastes=re.findall(r'^  (?:\w+: )?paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)$',text,re.M)
    for name,a,b,tail in [('starter',0,0,'')]+pastes:
        if 'on platform' in tail:continue
        l=stamp(name)
        for e in l.entities.values():
            x,y=l.xy(e)
            q=(x+int(a),y+int(b))
            if 10<=q[0]<=60 and -36<=q[1]<=-8:
                rows[q]=(e.name,l.dir(e) or 0,dict(e.attrs))
    for n,x,y in re.findall(r'carry ([\w-]+) \d+ in @(\d+),(-?\d+)',orders):
        recipe=rows[int(x),int(y)][2]['recipe']
        assert recipe==('copper-cable' if n=='copper-plate' else 'advanced-circuit')
    assert {k['name']:k['amount'] for k in CAT.recipe('advanced-circuit')['ingredients']}=={
        'electronic-circuit':2,'plastic-bar':2,'copper-cable':4}
    base=stamp(BANK)
    keys={p:f'run/{p[0]}_{p[1]}' for p in rows}
    entities={key:base.entity(key,rows[p][0],*p,rows[p][1],rows[p][2]) for p,key in keys.items()}
    graph=lanes.build(carriers.graph(replace(base,entities=entities,wires=()),CAT),CAT)
    def check(a,b,item):
        sources=[q for q in graph.nodes if q[0]==keys[a]]
        reached=lanes.reach(graph,sources,items=(item,))
        assert keys[b] in {k for k,_ in reached},(a,b,item)
    for loom,pair in [(20,(16,24)),(32,(28,36)),(43,(39,47)),(54,(50,58))]:
        for x in pair:
            check((loom,-25),(x,-23),'copper-cable')
            check((loom,-25),(x,-27),'copper-cable')
            check((x,-27),(x,-23),'electronic-circuit')
            check((x,-23),(50,-19) if loom>=43 else (35,-19),'advanced-circuit')
    check((35,-17),(40,-10),'advanced-circuit')


if __name__=='__main__':
    force(research='none')
    for path in ('kilnway-open.plan','kilnway.plan'):
        verify(path)
    print('Both chip plans passed circuit, cable, stock and blue-science routing checks.')

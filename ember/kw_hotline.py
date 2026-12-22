"""Replace four long-handed transfers in place as the smelters double output.

python -B kw_hotline.py --build
The campaign can still start every machine with the original lifts. This
order only opens after there are eight spare underground belts.
"""
from collections import Counter
from pathlib import Path
import sys
from fk.api import Catalog, Effort, Options, Scoped, force, judge, read_layout, route, write_layout
from kw_firstshift import signatures
from kw_nets_test import compiled, interrupt

LIFTS=((-54,39),(-54,31),(-54,8),(-47,-26))


def span(x,y):
    # Only the two existing transfer endpoints may be built on. Keep
    # the three intervening tiles clear for the other workshop lines.
    return [(x+i,y) if y==-26 else (x,y+i) for i in range(-2,3)]


def routed():
    d,t,l=compiled('hotline')
    blocked={p for q in LIFTS for p in span(*q)[1:-1]}
    opts=Options(keep_off=frozenset(blocked),work=6000,
                 effort=Scoped(Effort(inserters=('inserter',),ground=True)))
    r=route(d,l,t,options=opts)
    assert not [f for f in r.findings if not f.warning],r.findings
    return d,t,r.layout


def orders():
    cells=[p for q in LIFTS for p in span(*q)[::2]]
    labels=['liftOut'+str(i) for i in range(len(cells))]
    return '\n'.join([
        '# With spare underground pairs replace the four lifts serving the upgraded furnaces.',
        '# Clear only the two old belts and the arm at each crossing.',
        '[','  when built steamIron and made steel-furnace >= 20 and free underground-belt >= 8',
        *(f'  {name}: decon {x},{y},{x},{y}' for name,(x,y) in zip(labels,cells)),
        '  when '+' and '.join('built '+label for label in labels),
        '  hotIronLine: paste kw_hotline.fkp @0,0 ghosts strict',']'])


def check(build):
    force(research='none')
    cat=Catalog.load()
    c,a,route_layout=routed()
    assert len(route_layout.entities)==8
    assert all(e.name=='underground-belt' for e in route_layout.entities.values())
    ends={p for q in LIFTS for p in span(*q)[::4]}
    assert {route_layout.xy(e) for e in route_layout.entities.values()}==ends
    interrupt(c,a,route_layout,ends)
    d,t,base=compiled('hotline_path')
    assert signatures(base)==sum((signatures(read_layout('kw_'+s+'.fkp'))
                                  for s in ('steamfeed_iron','redstock_iron')),Counter())
    before=judge(d,base,t)
    assert 1.2<before.of('line/iron').got<1.3
    old={base.xy(e):k for k,e in base.entities.items()}
    assert all(base.entities[old[q]].name=='long-handed-inserter' for q in LIFTS)
    assert all(base.entities[old[q]].name=='transport-belt' for q in ends)
    remove=[old[q] for q in ends|set(LIFTS)]
    def install(stamp):
        return base.with_entities(remove=remove,add=[
            base.entity('cross'+str(i),e.name,*stamp.xy(e),stamp.dir(e),
                        tuple((a,b) for a,b in e.attrs if a!='net'))
            for i,e in enumerate(stamp.entities.values())])
    full=install(route_layout)
    after=judge(d,full,t)
    assert after.verdict.complete and after.of('line/iron').got>=2.5,after.verdict
    dest='kw_hotline.fkp'
    if build:write_layout(route_layout,dest,catalog=cat)
    issued=read_layout(dest)
    assert signatures(issued)==signatures(route_layout)
    interrupt(d,t,install(issued),ends|{(-54,14),(-22,-35),(-18,-35),(-10,-35)})
    print('Four routed spans and complete plate path checked. Iron capacity',
          round(before.of('line/iron').got,3),'to',after.of('line/iron').got,'plates/s.')
    if not build:
        for p in ('kilnway.plan','kilnway-open.plan'):
            assert orders() in Path(p).read_text(encoding='utf8')


if __name__=='__main__':check('--build' in sys.argv)

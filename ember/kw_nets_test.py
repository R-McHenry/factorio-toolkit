"""Exercise FK nets on the issued designs and try alternate fuel routes in memory.

No game or changes to the physical templates. Run kw_headwater.py as well
for the drill-to-furnace and furnace-to-workshop checks across build orders.
"""
from fk.api import Effort, Options, Scoped, asks, elaborate, force, judge, route, standing_layout
from fk.design.source import load


def compiled(stem, **kwargs):
    design = elaborate(load('kw_'+stem+'.fk'), **kwargs)
    return design, asks(design), standing_layout(design)


def check(d,t,l):
    result = judge(d,l,t)
    errors = [f for f in (*d.findings,*t.findings,*result.findings)
              if not f.warning or f.code in ('direction','port-off-edge')]
    assert result.verdict.complete and not errors,(result.verdict,errors[:3])


def interrupt(d,t,l,positions):
    check(d,t,l)
    keys = {l.xy(e):k for k,e in l.entities.items()}
    for p in positions:
        cut = l.with_entities(remove=[keys[p]])
        assert not judge(d,cut,t).verdict.complete,('undetected cut',p)


def coal(last, crossing=None):
    d,t,l = compiled('coalrun',module='CoalRun',params={'last':last})
    # The head is a passive belt span between two powered pickups.
    # Keep the underground crossing free for the southbound ore.
    opts = Options(effort=Scoped(Effort(ground=True,inserters=('inserter',))),
                   keep_off=frozenset() if crossing is None else frozenset({(crossing,0)}))
    routed = route(d,l,t,options=opts).layout
    check(d,t,routed)
    assert all(e.name in ('transport-belt','underground-belt') for e in routed.entities.values())
    return routed


def test():
    force(research='none')
    tap = compiled('headwater_coal')
    interrupt(*tap,[(65,26)])
    straight = coal(29)
    shape = lambda l,i,j:{(l.xy(e)[0]-i,l.xy(e)[1]-j,l.dir(e),e.name)
                         for e in l.entities.values() if e.name.endswith('belt')}
    assert shape(straight,0,0)==shape(tap[2],52,26)
    print('FK routed the 30-tile coal approach exactly.')
    for item in ('iron-ore','copper-ore'):
        d,t,ref = compiled('headwater_head',module='OreHead',params={'ore':item})
        assert set(d.nets)=={'ore','coal'}
        interrupt(d,t,ref,[(-2,-2),(3,-2),(-6,-7),(6,-7),(4,-8)])
        old = [k for k,e in ref.entities.items() if ref.xy(e)[1]==-8]
        for hole in (0,-2):
            span = coal(14,hole+8)
            pieces = [ref.entity(k,e.name,span.xy(e)[0]-8,-8,span.dir(e),e.attrs)
                      for k,e in span.entities.items()]
            trial = ref.with_entities(remove=old,add=pieces)
            check(d,t,trial)
            ends = sorted(trial.xy(e)[0] for e in pieces if e.name=='underground-belt')
            assert len(ends)==2 and ends[0]<hole<ends[1]
            print(item,'crossing',hole,'underground ends',ends,'all five outputs connected')
    interrupt(*compiled('headwater_mill'),[(104,26),(105,32),(106,32)])
    interrupt(*compiled('headwater_copper'),[(30,-161)])
    print('Both head variants, the copper mine, fuel line and stacked mill reject broken connections.')


if __name__=='__main__':
    test()

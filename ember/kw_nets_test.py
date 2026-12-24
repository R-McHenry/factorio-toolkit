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
    # Remove every kind of transfer. Replacing a net with a port-only
    # wrapper must fail even if the issued layout still looks identical.
    for stem, cuts in (
        ('crate_wire',[(-11,38),(-10,41)]),
        ('crate_bin',[(24,58),(23,59),(22,59)]),
        ('foundryarms_boost',[(-12,46),(-14,44),(-14,43)]),
        ('borrow',[(x,-12) for x in range(42,58,3)]),
        ('doublehand',[(-9,43),(-10,43)]),
        ('firstshift_iron',[(-49,17),(-48,23),(-5,46),(-5,49),(-5,50)]),
        ('foundryarms_iron',[(-8,48),(-8,44),(-10,46),(-11,45)]),
        ('sprint_north',[(-6,7),(-6,13)]),
        ('twintap_run',[(-12,38),(-6,42),(-8,42),(-10,40)]),
        ('mineunlock_direct',[(37,16),(41,16),(45,16),(43,14),(36,18),(46,18)]),
        ('mineunlock_arms',[(49,16),(43,18)]),
        ('mineunlock_supply',[(39,45),(37,29),(36,19),(46,19),(38,27),(38,18)]),
        ('westtunnel',[(-64,69),(-71,73),(-73,73)]),
        ('westport',[(-63,60),(-63,64),(-62,66),(-58,66),(-88,72),(-70,77),(-56,69),(-56,68),(-57,63)]),
        ('redpower_coal',[(-63,39),(-64,53),(-64,55)]),
        ('amspur',[(28,46),(29,35),(25,36),(23,34)]),
        ('pitcrew',[(28,54),(28,51),(27,35),(27,34)]),
        ('pit_south',[(-117,60),(-137,60)]),
        ('pit_north',[(-117,58)]),
        ('pressore',[(-16,82),(-11,90),(-1,86)]),
        ('pressore_cross',[(-1,70),(-1,68)]),
        ('rivet',[(18,36),(24,38),(27,39)]),
        ('siegefeed',[(27,44),(29,44),(33,44)]),
        ('armfeed',[(9,47),(11,36),(17,36),(18,31)]),
        ('blueboost',[(-42,13),(-33,11),(-18,13)]),
        ('bluerun',[(-6,19)]),
        ('haulrun',[(21,-13)]),
        ('motorsupply',[(-51,54),(-45,44),(-46,44)]),
        ('researchdrive',[(-29,36),(-44,21),(-41,19)]),
        ('techfeed_gears',[(8,39),(5,36),(3,33),(2,29)]),
        ('techfeed_return',[(11,49),(14,46),(16,44),(90,62),(2,59)]),
        ('scholar_motors',[(-42,17),(-39,17),(-36,17),(-33,17),(-37,17),
                           (-34,17),(-42,18),(-40,13),(-34,13),(-41,12)]),
        ('relayworks_steel',[(-75,61),(-74,61),(-76,65),(-81,66),(-88,67),(-103,70),(-82,71),(-74,71)]),
        ('steelexport',[(-50,63)]),
        ('scholar_steel',[(-42,54),(-30,55),(-31,45),(-26,50)]),
    ):
        interrupt(*compiled(stem),cuts)
    print('Construction and science feeds reject interrupted routes.')
    # Cross-order shops also verify their physical match to the stamps that
    # the plan issues independently. The return lift uses the router.
    from kw_beltshop import test as beltshop
    from kw_copperyard import verify as copperyard
    from kw_pitboards import toolfeed
    from kw_pitstart import routed
    from fk.api import read_layout
    beltshop()
    copperyard()
    toolfeed(read_layout('kw_pitboards.fkp'))
    for stem in ('returnlift','walllift'):
        d,t,l=routed(stem)
        assert judge(d,l,t).of('lift/bricks').got>=0.6
    from kw_wallfeed import lift_source
    from pathlib import Path
    assert Path('kw_wallfeed_lift.ent').read_text()==lift_source()
    interrupt(*compiled('wallfeed'),[(65,9),(66,9),(63,12),(61,12),(45,12)])
    interrupt(*compiled('quarry_line'),[(64,5),(64,4),(68,1),(65,0),(76,7)])
    print('FK routed the same crossing north to storage and west to the wall press.')
    # Include the secondary pickups as well as their parent workshops.
    from kw_bench import check as machines
    from kw_blueworks import sections
    from kw_crank import extension
    machines()
    sections()
    extension()
    from kw_ironworks import verify as ironworks
    from kw_rigshop import build as rigshop
    ironworks()
    rigshop()
    from kw_clockwork import build as arm_gears
    arm_gears()
    from kw_armworks import build as wing
    wing()


if __name__=='__main__':
    test()

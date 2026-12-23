"""Give stocked drills a head start without spending the first inserters."""
from fk.api import Catalog, Effort, Options, Scoped, force, read_layout, route
from kw_nets_test import compiled, interrupt
from kw_westbelts import compile_site
from pathlib import Path
import sys

PILOT='kw_pitstart'
SITE='kw_quarry_line'
KILNS='kw_quarry_fire'
PADS={(66,-7),(66,-10),(66,-13)}
ORDERS="""[
  pitDrills: paste kw_pitstart.fkp @0,0 ghosts strict
  at 92m20s
  brickOvens: paste kw_quarry_fire.fkp @0,0 ghosts strict
  eastpit: paste kw_quarry_line.fkp @0,0 ghosts
]
# Fire the kilns independently of the chests and of the long coal crossing.
[
  when built brickOvens
  carry coal 24 in @70,6 --inventory fuel
  carry coal 24 in @72,6 --inventory fuel
  carry coal 24 in @74,6 --inventory fuel
  carry coal 24 in @76,6 --inventory fuel
]
# The original machine makes its own expansion stock. Empty it even if the
# output chest at (24,35) and its inserter are still under construction.
on pressMachines repeat 15s when time < 155m and finished @24,32 >= 1 and ghosts assembling-machine-1 >= 1 and have assembling-machine-1 < 8 do carry assembling-machine-1 10 out @24,32
on drillPickup repeat 30s when time >= 94m and time < 130m and finished @28,32 >= 1 and ghosts electric-mining-drill >= 1 do carry electric-mining-drill 2 out @28,32"""

def routed(stem='returnlift'):
    """Solve the crossing with the pole and live coal belt already present."""
    force(research='none')
    d,t,fixed=compiled(stem)
    opts=Options(effort=Scoped(Effort(ground=True,inserters=('long-handed-inserter',))),work=1400)
    answer=route(d,fixed,t,options=opts)
    assert not [f for f in answer.findings if not f.warning],answer.findings
    new=set(answer.layout.entities)-set(fixed.entities)
    key,=new
    hand=answer.layout.entities[key]
    assert hand.name=='long-handed-inserter'
    lane,=[e for e in fixed.entities.values() if e.name=='transport-belt'
           and ((fixed.dir(e) or 0)-answer.layout.dir(hand))%8==4]
    interrupt(d,t,answer.layout,[answer.layout.xy(hand),fixed.xy(lane)])
    return d,t,answer.layout


def source():
    # Keep the other 81 sites and their settings exactly as rangequarry issued them.
    # Preserve the original pole's position in the file for the cross-order links.
    _,_,lift=routed()
    def literal(e):
        x,y=lift.xy(e)
        direction='' if e.name.endswith('pole') else ' '+'NESW'[(lift.dir(e) or 0)//4]
        return f'{e.name} {x},{y}'+direction
    hand,=[e for e in lift.entities.values() if 'inserter' in e.name]
    pole,=[e for e in lift.entities.values() if e.name.endswith('pole')]
    top,=[e for e in lift.entities.values() if lift.xy(e)==(64,3)]
    replacements={(64,5):literal(pole),(64,6):literal(hand),(64,3):literal(top)}
    rows=[]
    for line in Path('rangequarry.fkp').read_text().splitlines():
        if not line.startswith('e '):continue
        spec=line.split(' ',2)[2]
        pos=tuple(map(int,spec.split()[1].split(',')))
        if pos not in PADS and not spec.startswith('stone-furnace '):
            rows.append(replacements.get(pos,spec))
    return '\n'.join(rows)+'\n'


def build():
    Path(SITE+'.ent').write_text(source(),encoding='utf8')
    compile_site(Catalog.load(),True,SITE)


def check():
    assert source()==Path(SITE+'.ent').read_text(), 'Regenerate with --build'
    compile_site(Catalog.load(),False,SITE)
    def parts(stem):
        a=read_layout(stem+'.fkp')
        return {a.xy(e):(e.name,a.dir(e) or 0,dict(e.attrs))for e in a.entities.values()}
    a,b=parts(PILOT),parts(SITE)
    assert set(a)==PADS and all(n=='electric-mining-drill' and d==4 for n,d,t in a.values())
    h=parts(KILNS)
    assert set(h)=={(x,6) for x in range(70,77,2)}
    original=parts('rangequarry')
    assert original[64,5][0]=='small-electric-pole'
    assert all(original[64,y][0]=='underground-belt' for y in (3,6))
    original[64,3]=('transport-belt',0,{})
    original[64,6]=original[64,5]
    original[64,5]=('long-handed-inserter',8,{})
    assert len(a)+len(b)+len(h)==84 and a|b|h==original
    assert not any(n=='underground-belt' for n,d,attrs in b.values())
    assert all(n=='stone-furnace' for n,_,_ in h.values())
    for f in ('kilnway.plan','kilnway-open.plan'):
        p=Path(f).read_text()
        assert 'wire @64,6 small-electric-pole @65,1 small-electric-pole copper' in p
        assert ORDERS[ORDERS.index('  brickOvens:'):ORDERS.index('\non drillPickup')] in p
    assert ORDERS in Path('kilnway.plan').read_text()
    r=Catalog.load().entity('roboport')['construction_radius']
    for pos,(name,d,_) in a.items():
        assert all(-r<=x-33<r and -r<=y-41<r for x,y in Catalog.load().cells(name,pos,d))
    print('Three drills start within the initial port reach. 84 sites, one long arm across the coal belt, no undergrounds.')

if __name__=='__main__':
    if '--build' in sys.argv:build()
    check()

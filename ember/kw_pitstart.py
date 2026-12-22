"""Give stocked drills a head start without spending the first inserters."""
from fk.api import Catalog,read_layout
from spine_build import Parts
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

def build():
    p,w,h=Parts(),Parts(),Parts()
    for line in Path('rangequarry.fkp').read_text().splitlines():
        if not line.startswith('e '):continue
        spec=line.split(' ',2)[2]
        x,y=map(int,spec.split()[1].split(','))
        group=p if (x,y) in PADS else h if spec.startswith('stone-furnace ') else w
        group.lines.append(spec)
    assert p.lines==Path(PILOT+'.ent').read_text().splitlines()
    h.save(KILNS)
    w.save(SITE)

def check():
    def parts(stem):
        a=read_layout(stem+'.fkp')
        return {a.xy(e):(e.name,a.dir(e) or 0,dict(e.attrs))for e in a.entities.values()}
    a,b=parts(PILOT),parts(SITE)
    assert set(a)==PADS and all(n=='electric-mining-drill' and d==4 for n,d,t in a.values())
    h=parts(KILNS)
    assert set(h)=={(x,6) for x in range(70,77,2)}
    assert len(a)+len(b)+len(h)==84 and a|b|h==parts('rangequarry')
    assert all(n=='stone-furnace' for n,_,_ in h.values())
    for f in ('kilnway.plan','kilnway-open.plan'):
        p=Path(f).read_text()
        assert ORDERS[ORDERS.index('  brickOvens:'):ORDERS.index('\non drillPickup')] in p
    assert ORDERS in Path('kilnway.plan').read_text()
    r=Catalog.load().entity('roboport')['construction_radius']
    for pos,(name,d,_) in a.items():
        assert all(-r<=x-33<r and -r<=y-41<r for x,y in Catalog.load().cells(name,pos,d))
    print('Three drills start within the initial port reach. All 84 quarry placements preserved.')

if __name__=='__main__':
    if '--build' in sys.argv:build()
    check()

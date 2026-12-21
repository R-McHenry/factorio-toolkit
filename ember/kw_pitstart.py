"""Give stocked drills a head start without spending the first inserters."""
from fk.api import Catalog,read_layout
from spine_build import Parts
from pathlib import Path
import sys

PILOT='kw_pitstart'
SITE='kw_pitstart_works'
PADS={(66,-7),(66,-10),(66,-13)}
ORDERS="""[
  pitDrills: paste kw_pitstart.fkp @0,0 ghosts strict
  at 92m20s
  eastpit: paste kw_pitstart_works.fkp @0,0 ghosts
]
on drillPickup repeat 30s when time >= 94m and time < 130m and finished @28,32 >= 1 and ghosts electric-mining-drill >= 1 do carry electric-mining-drill 2 out @28,32"""

def build():
    p,w=Parts(),Parts()
    for line in Path('rangequarry.fkp').read_text().splitlines():
        if not line.startswith('e '):continue
        spec=line.split(' ',2)[2]
        x,y=map(int,spec.split()[1].split(','))
        (p if (x,y) in PADS else w).lines.append(spec)
    p.save(PILOT)
    w.save(SITE)

def check():
    def parts(stem):
        a=read_layout(stem+'.fkp')
        return {a.xy(e):(e.name,a.dir(e) or 0,dict(e.attrs))for e in a.entities.values()}
    a,b=parts(PILOT),parts(SITE)
    assert set(a)==PADS and all(n=='electric-mining-drill' and d==4 for n,d,t in a.values())
    assert not a.keys()&b.keys() and a|b==parts('rangequarry')
    assert ORDERS in Path('kilnway.plan').read_text()
    r=Catalog.load().entity('roboport')['construction_radius']
    for pos,(name,d,_) in a.items():
        assert all(-r<=x-33<r and -r<=y-41<r for x,y in Catalog.load().cells(name,pos,d))
    print('Three drills start within the initial port reach. All 84 quarry placements preserved.')

if __name__=='__main__':
    if '--build' in sys.argv:build()
    check()

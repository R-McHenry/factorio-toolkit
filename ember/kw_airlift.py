"""Deploy both robot types from the starter, then empty the bus mall into an active port."""
from pathlib import Path
import re, sys
from fk.api import Catalog, parse_plan, read_layout
from spine_build import Parts

BENCH = 'kw_airlift'
# The old robot cell is removed by the swarm refit. Share the frame feed at
# -25,1 and the westward belt to the inserter at -14,-26. The old requester
# was recovered, so order 12 pairs of reds a batch directly into the machine.
ORDERS = """[
  when done swarmWing and research logistic-robotics
  courier: paste kw_airlift.fkp @0,0 ghosts strict
  when built courier
  carry advanced-circuit 24 in @-28,1 --slot 0
]
on courierRed repeat 45s when built courier and robots logistic < 320 and free advanced-circuit >= 24 do carry advanced-circuit 24 in @-28,1 --slot 0
on releaseHaulers repeat 30s when robots logistic < 500 and free logistic-robot >= 10 do carry logistic-robot 10 in @-14,-23
on releaseBuilders repeat 30s when robots construction < 800 and free construction-robot >= 10 do carry construction-robot 10 in @-14,-23"""

def build():
    p=Parts()
    p.put('assembling-machine-1',-28,1,'recipe=logistic-robot')
    p.put('inserter',-26,1,'E')
    p.put('inserter',-28,3,'N')
    p.save(BENCH)

DUAL = """[
  when built hatchTip and research logistic-robotics
  recipe @-28,1 assembling-machine-2 logistic-robot
  carry advanced-circuit 24 in @-28,1 --slot 0
]
on courierRed repeat 160s when research logistic-robotics and built hatchTip and robots logistic < 500 and free advanced-circuit >= 69 do carry advanced-circuit 24 in @-28,1 --slot 0"""

def integrate(plan):
    if 'kw_hatchery_tip.fkp' in plan:
        return plan
    if 'courier: paste' not in plan:
        plan=plan.replace('# Four connected mine rows.', ORDERS+'\n# Four connected mine rows.')
    return plan

def check(plan):
    parse_plan(plan)
    if 'kw_hatchery_tip.fkp' in plan:
        import kw_hatchery
        from kw_haulrun import ORDERS as HAUL
        assert (HAUL if 'blueTail: paste' in plan else DUAL) in plan
        assert 'on releaseHaulers ' in plan and 'on releaseBuilders ' in plan
        assert 'hatchDesk: decon -28,-2,-28,-2' in plan
        assert 'when built hatchDesk\n  hatchTip:' in plan
        kw_hatchery.check()
        return
    assert ORDERS in plan
    assert 'decon -30,1,-26,1' in plan and 'turn @-25,1 transport-belt W' in plan
    cat=Catalog.load()
    assert cat.recipe('logistic-robot')['ingredients'][0]['name']=='advanced-circuit'
    bench=read_layout(BENCH+'.fkp')
    occupied={q for e in bench.entities.values()for q in bench.cells(cat,e)}
    for name,dx,dy,tail in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',plan):
        if name==BENCH or 'on platform' in tail:continue
        l=read_layout(name+'.fkp')
        for e in l.entities.values():
            for x,y in l.cells(cat,e):
                assert (x+int(dx),y+int(dy)) not in occupied,(name,x,y)
    # This is a measured post-refit footprint, with the previous AMs gone.
    import json
    with Path('../.game/ember/plays/kw_supply125.jsonl').open() as f:
        seen=[json.loads(s)['result']['seen'] for s in f if '"row": "view"' in s and 'read -80,-55,371,200' in s][-1]
    d={}
    for k,b in seen.items():
        i,j,n=k.split('/')[-1].split(',')
        d[int(i),int(j)]=n.split('#')[0]
    assert not occupied.intersection(d)
    assert d[-25,1]=='transport-belt' and d[-28,4]=='underground-belt'
    assert d[-14,-23]=='roboport'
    for x,y in ((-26,1),(-28,3),(-28,1)):
        assert any(n=='small-electric-pole' and max(abs(i-x),abs(j-y))<=2 for (i,j),n in d.items())
    print('Logistic robot bench, common output, launch port and both mall dispatches checked.')

if __name__=='__main__':
    if '--build' in sys.argv:build()
    check(integrate(Path('kilnway.plan').read_text()))

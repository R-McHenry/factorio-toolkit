"""Verify the seven issued western stamps together, including both return belts."""
from collections import Counter
from pathlib import Path
import sys

from fk.api import force, read_layout
from kw_firstshift import signatures
from kw_nets_test import compiled, check, interrupt, coal

ORDERS = {
    'westDig': 'pit_south', 'westNorth': 'pit_north',
    'coalHopper': 'westhopper', 'westMix': 'westmill_bridge', 'westRow': 'westmill_bank',
    'westBins': 'stores_west', 'westLink': 'westmill_end',
}


def verify(cuts=False):
    force(research='none')
    # FK re-routes the span with both ore crossings kept clear. Rotate
    # the horizontal CoalRun south and check every endpoint on the stamp.
    run=coal(4,3)
    assert {run.xy(e) for e in run.entities.values()}.isdisjoint({(1,0),(3,0)})
    mix=read_layout('kw_westmill_bridge.fkp')
    actual={(mix.xy(e),e.name,mix.dir(e),dict(e.attrs).get('ug'))
            for e in mix.entities.values() if mix.xy(e)[0]==-117 and 57<=mix.xy(e)[1]<=61}
    expected={((-117-b,57+a),e.name,((run.dir(e) or 0)+4)%16,dict(e.attrs).get('ug'))
              for e in run.entities.values() for a,b in [run.xy(e)]}
    assert actual==expected,(actual,expected)
    assert not any(e.name=='long-handed-inserter' for e in mix.entities.values())
    plan=Path('kilnway-open.plan').read_text()
    stamps=Counter()
    for label,stem in ORDERS.items():
        assert plan.count(f'  {label}: paste kw_{stem}.fkp @0,0 ghosts strict')==1
        stamps+=signatures(read_layout(f'kw_{stem}.fkp'))
    d,t,l=compiled('ironworks')
    assert signatures(l)==stamps
    assert len(d.nets)==181
    check(d,t,l)
    print(len(l.entities),'issued sites,',len(d.nets),'FK nets across the mine, mixer, furnaces, stores and steel tunnel.',flush=True)
    if cuts:
        # Test the complete line at the boundaries of the separately issued
        # orders, and both return arms even when the direct pickup survives.
        points=[(-134,58),(-124,60),(-78,51),(-110,52),(-113,52),(-117,57),(-117,61),(-113,56),(-113,64),
                (-94,55),(-86,65),(-95,60),(-69,59),(-70,62),(-64,60),(-60,60)]
        interrupt(d,t,l,points)
        print(len(points),'broken connections rejected.')


if __name__=='__main__':
    verify('--cuts' in sys.argv)

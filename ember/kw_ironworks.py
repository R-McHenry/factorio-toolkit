"""Verify the six issued western stamps together, including both return belts."""
from collections import Counter
from pathlib import Path
import sys

from fk.api import force, read_layout
from kw_firstshift import signatures
from kw_nets_test import compiled, check, interrupt

ORDERS = {
    'westDig': 'pit_south', 'westNorth': 'pit_north',
    'westMix': 'westmill_bridge', 'westRow': 'westmill_bank',
    'westBins': 'stores_west', 'westLink': 'westmill_end',
}


def verify(cuts=False):
    force(research='none')
    plan=Path('kilnway-open.plan').read_text()
    stamps=Counter()
    for label,stem in ORDERS.items():
        assert plan.count(f'  {label}: paste kw_{stem}.fkp @0,0 ghosts strict')==1
        stamps+=signatures(read_layout(f'kw_{stem}.fkp'))
    d,t,l=compiled('ironworks')
    assert signatures(l)==stamps
    assert len(d.nets)==177
    check(d,t,l)
    print(len(l.entities),'issued sites,',len(d.nets),'FK nets across the mine, mixer, furnaces, stores and steel tunnel.',flush=True)
    if cuts:
        # Test the complete line at the boundaries of the separately issued
        # orders, and both return arms even when the direct pickup survives.
        points=[(-134,58),(-124,60),(-117,59),(-113,56),(-113,64),
                (-94,55),(-86,65),(-95,60),(-69,59),(-70,62),(-64,60),(-60,60)]
        interrupt(d,t,l,points)
        print(len(points),'broken connections rejected.')


if __name__=='__main__':
    verify('--cuts' in sys.argv)

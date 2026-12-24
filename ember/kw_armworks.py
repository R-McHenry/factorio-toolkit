"""Run the six-press arm wing from AM1s and keep the AM2 upgrades optional."""
from collections import Counter
import sys
from fk.api import Catalog, force, read_layout, write_layout
from kw_nets_test import compiled, interrupt
from kw_firstshift import signatures


def build(save=False):
    force(research='none')
    d,t,l=compiled('armworks')
    # Every new AM1 occupies the old AM2's exact site.
    previous=read_layout('kw_stores_arms.fkp')
    early=Counter()
    for (p,face,n,attrs),qty in signatures(previous).items():
        early[p,face,'assembling-machine-1' if n=='assembling-machine-2' else n,attrs]+=qty
    assert signatures(l)==early
    assert sum(e.name=='assembling-machine-1' for e in l.entities.values())==6
    assert len(d.nets)==8
    interrupt(d,t,l,[(99,70),(105,65),(95,67),(100,71),(95,75),(95,79),
                     (92,76),(92,78),(93,77),(97,76),(97,80)])
    if save:write_layout(l,'kw_armworks.fkp',catalog=Catalog.load())
    issued=read_layout('kw_armworks.fkp')
    assert signatures(issued)==early
    print('Six first-tier presses. Eight FK nets, eleven cuts. All 96 sites preserved.',flush=True)
    return issued


if __name__=='__main__':
    wing=build('--build' in sys.argv)
    if '--lab' in sys.argv:
        from kw_armwing import test
        test([wing],early=True)

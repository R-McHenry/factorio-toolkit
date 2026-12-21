"""Supply drills and AM2s from the iron return that also feeds the inserter shop."""
from kw_rim import existing
from spine_build import Parts
from fk.api import read_layout
import sys

def build():
    p=Parts()
    p.put('inserter',14,38,'N')
    p.row(14,15,39)
    p.put('transport-belt',16,39,'N')
    p.row(16,16,38)
    for x,t in ((17,'in'),(22,'out'),(23,'in'),(26,'out')):
        p.put('underground-belt',x,38,'E ug='+t)
    # The medium pole at 28,38 prevents a straight exit. Turn down
    # before the pole and sideload northbound iron at 29,39.
    p.put('transport-belt',27,38,'S')
    p.put('transport-belt',27,39,'E')
    p.put('transport-belt',28,39,'E')
    p.save('kw_rivet')


def orders():
    return """[
  when done study and done pressFeed
  at 102m
  drillMetal: paste kw_rivet.fkp @0,0 ghosts strict
]
[
  when done drillMetal and free fast-inserter >= 2
  upgrade @8,56 inserter fast-inserter
  upgrade @9,56 inserter fast-inserter
]
[
  when done drillMetal and free fast-inserter >= 3
  upgrade @14,38 inserter fast-inserter
  upgrade @23,34 inserter fast-inserter
  upgrade @29,34 inserter fast-inserter
]"""


def check():
    cells,_=existing()
    l=read_layout('kw_rivet.fkp')
    d={l.xy(e):(e.name,l.dir(e) or 0)for e in l.entities.values()}
    assert all(cells[q]=='transport-belt' for q in ((8,57),(9,57),(14,37),(29,39)))
    assert cells[12,38]==cells[28,38]=='medium-electric-pole'
    assert d[14,38]==('inserter',0)
    assert all(d[x,38]==('underground-belt',4) for x in (17,22,23,26))
    assert d[27,38]==('transport-belt',8) and d[28,39]==('transport-belt',4)
    assert all(cells.get(q,n)==n for q,(n,_) in d.items())
    print('Drill/AM2 iron tied into 29,39 from the powered 14,38 tap.')


if __name__=='__main__':
    if '--build' in sys.argv:build()
    check()

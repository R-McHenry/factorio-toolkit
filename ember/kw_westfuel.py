"""Refuel the entire western iron bank independently of the explosives coal split."""
from pathlib import Path
import re
from fk.api import Catalog,read_layout,read_reading
from kw_westbelts import compile_site
NAME='kw_redpower_coal'


def orders():
    return """[
  at 93m
  # Leave the copper requester on copper. The iron pit supplies the western trunk.
  request @-50,30 requester-chest coal=120
  westFuel: paste kw_redpower_coal.fkp @0,0 ghosts strict
]
[
  when done westFuel and free fast-inserter >= 1
  upgrade @-51,30 inserter fast-inserter
]"""


def build():
    compile_site(Catalog.load(),True,NAME)


def check():
    cat=Catalog.load()
    plan=Path('kilnway.plan').read_text()
    allcells={}
    for stem,i,j in [('base',0,0)]+re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)',plan):
        if stem==NAME:continue
        l=read_reading('history90_layout.json').layout if stem=='base' else read_layout(stem+'.fkp')
        for e in l.entities.values():
            for a,b in l.cells(cat,e):
                allcells[a+int(i),b+int(j)]=e.name,l.dir(e) or 0
    l=read_layout(NAME+'.fkp')
    cells={p:(e.name,l.dir(e) or 0) for e in l.entities.values() for p in l.cells(cat,e)}
    assert not cells.keys()&allcells.keys(),cells.keys()&allcells.keys()
    assert allcells[-50,30][0]=='requester-chest'
    assert allcells[-51,30]==('inserter',4)
    assert allcells[-57,28][0]==allcells[-60,56][0]=='small-electric-pole'
    assert allcells[-61,56]==allcells[-61,27]==('transport-belt',0)
    assert cells[-62,56]==('inserter',4)
    assert cells[-63,56]==('transport-belt',12)
    assert cells[-64,54]==cells[-63,54]==('splitter',0)
    assert all(cells[-64,y][1]==0 for y in (53,55,56))
    assert all(cells[-63,y]==('transport-belt',0) for y in range(28,54))
    assert cells[-63,27]==cells[-62,27]==('transport-belt',4)
    assert allcells[-64,52]==('transport-belt',12)
    print('Pit coal feeds western iron and backs up copper. No coal is pulled off copper.')


if __name__=='__main__':
    build()
    check()

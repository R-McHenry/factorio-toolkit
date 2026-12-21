"""Refuel the entire western iron bank independently of the explosives coal split."""
from pathlib import Path
import re
from fk.api import Catalog,read_layout,read_reading
from spine_build import Parts
NAME='kw_westfuel'


def orders():
    return """[
  at 93m
  # The same requester supplies copper, iron and the new westward stack.
  request @-50,30 requester-chest coal=120
  westFuel: paste kw_westfuel.fkp @0,0 ghosts strict
  wire @-57,28 small-electric-pole @-62,29 small-electric-pole copper
]
[
  when done westFuel and free fast-inserter >= 1
  upgrade @-51,30 inserter fast-inserter
]
[
  when built westFuel and free fast-inserter >= 2
  upgrade @-60,54 inserter fast-inserter
  upgrade @-62,27 inserter fast-inserter
]"""


def build():
    p=Parts()
    p.pole(-62,29)
    for y in (27,28):p.put('inserter',-62,y,'E')
    p.col(-63,27,50)
    p.put('splitter',-64,51,'S')
    p.col(-63,52,52)
    p.row(-63,-61,53)
    p.col(-60,53,53)
    p.put('inserter',-60,54,'N')
    p.save(NAME)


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
    for y in (27,28):
        assert allcells[-61,y]==('transport-belt',0)
        assert cells[-62,y]==('inserter',4)
    assert cells[-60,54]==('inserter',0)
    assert allcells[-60,55]==('transport-belt',4)
    assert cells[-64,51]==cells[-63,51]==('splitter',8)
    assert all(cells[-63,y][1]==8 for y in range(27,53))
    print('West fuel reserve taps copper requester and drops on the south lane of the iron feed.')


if __name__=='__main__':
    build()
    check()

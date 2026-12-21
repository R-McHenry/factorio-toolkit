"""Pass half the starter iron around the two arm pickups and recombine downstream."""
from fk.api import Catalog, force, read_layout
from spine_build import Parts


def build():
    p=Parts()
    p.put('splitter',0,0,'E')
    p.row(1,2,-1)
    p.put('splitter',3,0,'E')
    p.save('kw_share','''module IronShare box (0,-1) (3,0) {
  lane = Literal<file="kw_share.ent"> @(0,0)
}
branch = IronShare @(97,60)
''')


def check():
    cat=Catalog.load()
    patch=read_layout('kw_share.fkp')
    cells={q:(e.name,patch.dir(e)) for e in patch.entities.values() for q in patch.cells(cat,e)}
    for x in (97,100):
        assert cells[x,60]==cells[x,59]==('splitter',4)
    assert {q for q in cells if q[1]==60}=={(97,60),(100,60)}
    for x in (98,99):
        assert cells[x,59]==('transport-belt',4)
    head=read_layout('sb_head.fkp')
    base={q:(e.name,head.dir(e)) for e in head.entities.values() for q in head.cells(cat,e)}
    for x in range(96,102):
        assert base[x,60]==('transport-belt',4)
    assert set(cells)&set(base)=={(97,60),(100,60)}
    print('Iron bypass rejoins the bus after both arm pickups')
    return set(cells)


if __name__=='__main__':
    force(research='none')
    build()
    check()

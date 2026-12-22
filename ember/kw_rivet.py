"""Split the return to feed the starter press, drills and AM1 line."""
from dataclasses import replace
from pathlib import Path
import sys

from fk.api import Catalog, read_layout
from fk.judge import carriers, lanes
from kw_rim import existing
from kw_westbelts import compile_site


def orders():
    return """[
  when done study and done pressFeed
  drillMetal: paste kw_rivet.fkp @0,0 ghosts strict
  wire @20,38 medium-electric-pole @23,37 small-electric-pole copper
]
[
  when built drillMetal and built pressFeed and have fast-inserter >= 2
  upgrade @23,34 inserter fast-inserter
  upgrade @29,34 inserter fast-inserter
]"""


def check():
    cat=Catalog.load()
    spur=compile_site(cat,False,'kw_armfeed')
    lift=compile_site(cat,False,'kw_rivet')
    outlet=read_layout('kw_amspur.fkp')
    footprint={p for e in lift.entities.values() for p in lift.cells(cat,e)}
    assert len(footprint)==13 and not any('underground' in e.name for e in lift.entities.values())
    for plan in ('kilnway.plan','kilnway-open.plan'):
        text=Path(plan).read_text()
        assert text.count(orders())==1
        other,_=existing(text.replace('paste kw_rivet.fkp','exclude kw_rivet.fkp'))
        assert not footprint.intersection(other),footprint.intersection(other)
        assert other[20,38]=='medium-electric-pole'
    # Verify both splitter exits, both long arms, and the two branches at the
    # receiving end with FK's directed lane graph. A gap at either lift fails.
    by_pos={}
    ents={}
    for i,layout in enumerate((spur,lift,outlet)):
        for e in layout.entities.values():
            key=f'route{i}/part{len(ents)}'
            x,y=layout.xy(e)
            by_pos[x,y]=key
            ents[key]=lift.entity(key,e.name,x,y,layout.dir(e) or 0,dict(e.attrs))
    g=lanes.build(carriers.graph(replace(lift,entities=ents,wires=()),cat),cat)
    ports=[k for k in g.nodes if k[0]==by_pos[14,37]]
    reachable={key for key,_ in lanes.reach(g,ports,items=('iron-plate',))}
    for q in ((16,37),(17,31),(16,36),(20,36),(22,38),(26,38),(29,39),(27,36),(29,35),(23,35)):
        assert by_pos[q] in reachable,q
    assert by_pos[28,40] not in reachable
    for x,y in ((18,36),(24,38)):
        assert any(max(abs(x-u),abs(y-v)) < cat.entity(kind+'-electric-pole')['supply_area_distance']
                   for u,v,kind in ((20,38,'medium'),(23,37,'small')))
    print('Split iron reaches the starter, drill and machine lines over both long arms.')


if __name__=='__main__':
    if '--build' in sys.argv:
        for f in ('kw_armfeed','kw_rivet'):
            compile_site(Catalog.load(),True,f)
    check()

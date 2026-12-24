"""Build the net-checked two ammunition shops in Ember with PYTHONPATH=C:/fk."""
from dataclasses import replace
from fk.api import Catalog, force, judge, write_layout
from fk.circuits.copper import wires_of
from kw_nets_test import compiled, interrupt

def build():
    force(research='none')
    design, table, layout = compiled('magazines')
    result = judge(design, layout, table)
    print(result.verdict, list(design.nets))
    for item in [*design.findings, *table.findings, *result.findings][:12]:
        print(item.code, item.msg)
    assert result.verdict.complete
    interrupt(design, table, layout, [(x,y+dy) for y in (132,142)
              for x,dy in ((358,0),(362,0),(360,2),(354,0),(366,0),(362,4))])
    ready = replace(layout, wires=tuple(wires_of(layout,Catalog.load())))
    write_layout(ready, 'kw_magazines.fkp')
    print('Checked', len(ready.entities), 'sites and',len(ready.wires), 'wires')

if __name__ == '__main__':
    build()

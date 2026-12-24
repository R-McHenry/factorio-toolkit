"""Build the net-checked requester extension to the ammunition shops in Ember with PYTHONPATH=C:/fk."""
from dataclasses import replace
from fk.api import Catalog, force, judge, write_layout
from fk.circuits.copper import wires_of
from kw_nets_test import compiled, interrupt

def build():
    force(research='none')
    design, table, layout = compiled('magloader')
    result = judge(design, layout, table)
    print(result.verdict, list(design.nets))
    for item in [*design.findings, *table.findings, *result.findings][:12]:
        print(item.code, item.msg)
    assert result.verdict.complete
    interrupt(design, table, layout, [(x,y+dy) for y in (132,142)
              for x,dy in ((358,0),(362,0),(360,2),(354,0),(366,0),(362,4))])
    interrupt(design, table, layout, [(x,y+dy) for y in (132,142)
              for x,dy in ((359,-2),(360,-2),(356,2),(364,2),(358,4))])
    _, _, old = compiled('magazines')
    cells = {old.xy(e):e.name for e in old.entities.values()}
    assert all((x, n) in {(layout.xy(e),e.name) for e in layout.entities.values()}
               for x,n in cells.items())
    extension = layout.with_entities(remove=[k for k,e in layout.entities.items() if layout.xy(e) in cells])
    assert len(extension.entities)==24
    ready = replace(extension, wires=tuple(wires_of(extension,Catalog.load())))
    write_layout(ready, 'kw_magloader.fkp')
    print('Checked', len(ready.entities), 'sites and',len(ready.wires), 'wires')

if __name__ == '__main__':
    build()

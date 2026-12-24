"""Build the net-checked launch-shop retrofit in Ember with PYTHONPATH=C:/fk."""
from dataclasses import replace
from fk.api import Catalog, force, judge, read_layout, write_layout
from fk.circuits.copper import wires_of
from kw_nets_test import compiled, interrupt

def build():
    force(research='none')
    design, table, layout = compiled('deckmill')
    result = judge(design, layout, table)
    print(result.verdict, list(design.nets))
    for item in [*design.findings, *table.findings, *result.findings][:12]:
        print(item.code, item.msg)
    assert result.verdict.complete
    interrupt(design, table, layout, [(314,-43), (326,-32), (321,-35), (317,-38), (317,-24)])
    def pieces(l):
        return {(l.xy(e), e.name, l.dir(e) or 0) for e in l.entities.values()}
    assert pieces(layout) == pieces(read_layout('kw_orbitpush.fkp'))
    ready = replace(layout, wires=tuple(wires_of(layout,Catalog.load())))
    write_layout(ready, 'kw_deckmill.fkp')
    print('Checked', len(ready.entities), 'sites and',len(ready.wires), 'wires')

if __name__ == '__main__':
    build()

"""Check the southwestern relay and keep its copper wire in the issued layout."""
from dataclasses import replace
from fk.api import Catalog, force, write_layout
from fk.circuits.copper import wires_of
from kw_nets_test import compiled, check

force(research='none')
design, table, layout = compiled('westpost')
check(design, table, layout)
out = replace(layout, wires=tuple(wires_of(layout, Catalog.load())))
assert len(out.entities) == 7 and len(out.wires) == 5
write_layout(out, 'kw_westpost.fkp')
print('Western relay and internal power line verified.')

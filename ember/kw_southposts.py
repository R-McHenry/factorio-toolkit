"""Rebuild the three southern defensive relays and their internal copper wires."""
from dataclasses import replace
from fk.api import Catalog, force, write_layout
from fk.circuits.copper import wires_of
from kw_nets_test import compiled, check

force(research='none')
design, table, layout = compiled('southposts')
check(design,table,layout)
out = replace(layout, wires=tuple(wires_of(layout,Catalog.load())))
assert len(out.entities) == 10 and len(out.wires) == 4
write_layout(out, 'kw_southposts.fkp')
print('Three relays with four internal copper connections.')

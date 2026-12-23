"""Structures and yellow science. The silo's branch goes first at both splitters: a rocket is what the ships, their planets and every later pack wait for, and the pack makers took three
structures of four while no research asked for a pack. out/yellow_first.fkp: those two splitters alone, for a rib that stands."""
from base import *


def first(d, lay):
    near = [k for k, e in lay.entities.items() if k.startswith("~l/") and e.name == "splitter" and lay.xy(e)[0] < 200]
    assert len(near) == 2, near
    lay = lay.with_entities(remove=near, add=[dataclasses.replace(e, attrs=(*e.attrs, ("output_priority", "left"))) for e in (lay.entities[k] for k in near)])
    write_layout(dataclasses.replace(lay.with_entities(remove=[k for k in lay.entities if k not in near]), wires=(), covers=()), os.path.join(OUT, "yellow_first.fkp"))
    return d, lay


d, lay = district("yellow", box=(141, 260, 214, 283), gate=True, edit=first)

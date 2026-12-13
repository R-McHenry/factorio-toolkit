"""fk.layout: the layout record (SPEC part 13).

- ``record``      ``Layout`` and its rows: entities, instances, nets, covers, wires (L1, L2)
- ``text``        the canonical ``.fkp`` text, and entity lines wherever one is written (L3)
- ``invariants``  what makes a layout malformed; the writer refuses one (I1)
- ``blueprint``   layout <-> blueprint string, without change (L4, G19)
- ``ops``         pasting one layout into another, turning, selecting by path (G17, G18, B4)
"""
from .record import Layout, Entity, InstRec, WireRec, key_owner, TOOLKIT, PLAYER
from .text import loads, dumps, load, save
from .invariants import invariants, InvariantError

__all__ = ["Layout", "Entity", "InstRec", "WireRec", "key_owner", "TOOLKIT", "PLAYER", "loads",
           "dumps", "load", "save", "invariants", "InvariantError"]

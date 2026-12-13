"""What a cover tool returns (Q1, Q10)."""
from __future__ import annotations

from dataclasses import dataclass

from ..report import Result

__all__ = ["Cover", "UNSERVED", "IDLE", "SPLIT"]

#: the codes of a cover's findings (Q10)
UNSERVED = "unserved"        # a target it leaves unserved
IDLE = "serves-nothing"      # an entity of the cover that serves no target
SPLIT = "not-one-network"    # a cover that is not one network, listing its parts


@dataclass(frozen=True)
class Cover(Result):
    """A cover: a layout holding only the cover's own entities (keys ``+<name>/...``), and for
    a power cover its copper wires (``Layout.wires``, Y13)."""
    name: str = ""
    layout: object = None           # fk.layout.Layout
    served: tuple = ()              # the keys of the targets it serves
    networks: tuple = ()            # each network's entity keys; one tuple when it is one network

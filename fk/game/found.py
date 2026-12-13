"""The nets that stand, from a reading alone (X3, X6).

Which entities carry which items between which machines. A found net has the same form as a
declared one (``fk.design.Net`` with resolved connections), with a generated name. Entities the
layout does not explain are in every view under their found nets; they are not a separate kind
of thing (X6).
"""
from __future__ import annotations

__all__ = ["found_nets", "name_of"]


def name_of(carriers) -> str:
    """A found net's generated name: stable for the same carriers (``found-<item>-<x>,<y>`` from
    its first carrier in cell order)."""
    # STUB
    raise NotImplementedError


def found_nets(reading, *, catalog=None):
    """The reading with its ``nets`` filled and each carrier's ``Seen.net`` set."""
    # STUB: fk.judge.carriers.graph over the reading's layout; connected carrier components by
    # lane contents (fk.judge.lanes); the machines at each component's ends are its connections.
    # From the prototype's walk.infer.
    # TEST: X3 a found net has the fields of a declared net and a generated name
    raise NotImplementedError

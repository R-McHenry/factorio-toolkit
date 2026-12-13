"""The invariants of a layout (I1, J6).

The writer refuses a layout that breaks one, and this is the only thing that stops a build by
itself. The invariants are:

- two entities on one cell;
- an entity outside its module's area;
- a key whose owner does not resolve (no such instance, net or cover in the layout);
- a duplicate key;
- a carrier with no net or with two nets (on one lane);
- a line that does not parse.
"""
from __future__ import annotations

from ..report import Broken, Finding

__all__ = ["InvariantError", "invariants", "CARRIERS"]

#: the entity types that carry a net (N2)
CARRIERS = ("transport-belt", "underground-belt", "splitter", "inserter", "pipe",
            "pipe-to-ground", "pump", "loader")


class InvariantError(Broken):
    """A layout that breaks an invariant was handed to the writer (I1)."""

    def __init__(self, findings):
        super().__init__("; ".join(f.text() for f in findings[:5])
                         + (f" (and {len(findings) - 5} more)" if len(findings) > 5 else ""))
        self.findings = tuple(findings)


def invariants(layout, catalog) -> tuple:
    """Every invariant a layout breaks, as findings with code ``malformed``."""
    # STUB: the prototype's fkp.invariants, for the six above
    # TEST: I1 each of the six, one layout apiece, is refused by the writer and by nothing else
    raise NotImplementedError

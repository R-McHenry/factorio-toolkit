"""Wire networks as written, resolved, and checked (Y3-Y7, M18).

``wire NAME red|green: drivers -> readers`` is one wire network of one colour. Each end is a
connector of a named entity of the module's Literal, or a wire port; a wire reaches into another
module only through its wire port (Y4, M14). Wires that meet at a wire port are one network.
Which signals share a wire is the player's choice: signals from several drivers add, and the
build says which wires have more than one driver (Y6).
"""
from __future__ import annotations

__all__ = ["resolve", "checks"]


def resolve(wire_lines, instances, ports, names):
    """The written wires of a design -> (``WireNet`` values by path, findings)."""
    # STUB: resolve each end to an entity key and connector; join at wire ports
    # TEST: Y4 a wire end that names an entity inside another module is refused
    raise NotImplementedError


def checks(wires) -> tuple:
    """Findings: a wire with no driver, a wire with no reader, two wires of one colour on one
    connector (Y7); and, as a note, each wire with more than one driver (Y6)."""
    # STUB
    # TEST: Y6 Y7 each of the four
    raise NotImplementedError

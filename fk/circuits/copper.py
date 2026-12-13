"""Copper wires (Y13-Y17).

Measured in the game (2.1.27): poles pasted in one blueprint get exactly the copper wires the
blueprint lists. A pasted pole joins a pole in its reach that the blueprint does not list,
standing or ghost. A paste adds a listed wire between standing poles and removes none. A pole
that dies leaves a ghost that keeps its wires. A pole removed with no ghost left joins its
former neighbours to each other.

So for every pole the toolkit lays, the copper wires in the game are the ones the layout has
(Y13): every write that lays a pole lists each pole within reach of it, standing or ghost, with
the layout's wires (Y14). Nothing reacts in the game after a write (Y15, X15).
"""
from __future__ import annotations

__all__ = ["wires_of", "paste_set", "extra_wires"]


def wires_of(layout, catalog) -> tuple:
    """The copper ``WireRec`` rows a layout's poles should have: poles of one power net id within
    reach are joined along a spanning set, poles of different ids never (Y13, Q6)."""
    # STUB
    raise NotImplementedError


def paste_set(layout, laying, reading, catalog):
    """For a write that lays the poles ``laying``: every pole within reach of one of them,
    standing or ghost, from the reading, with the layout's wires among them all (Y14). The
    blueprint the paste sends lists these, so the game makes no wire of its own."""
    # STUB
    # TEST: Y14 holds for a paste of one pole and for direct placement
    # TEST: Y16 a pole lost with no ghost is laid again by the same paste, with its wires
    raise NotImplementedError


def extra_wires(layout, reading, catalog) -> tuple:
    """The copper wires in a reading that the layout lacks (Y17, X7): what a pole placed by hand
    made. Cutting them is a call (X13)."""
    # STUB
    raise NotImplementedError

# TEST: Y13 after a paste the game's copper wires equal the layout's (oracle)
# TEST: Y15 the same save with the same actions gives the same wires

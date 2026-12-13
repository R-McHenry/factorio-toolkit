"""``cover beacons``: beacons (Q1, Q4, Q8).

Every target machine is in the effect area of as many beacons as the player asks for it.
Beacons have no connection rule (Q8).
"""
from __future__ import annotations

from .result import Cover

__all__ = ["cover_beacons", "check_beacons"]


def cover_beacons(layout, wants, *, beacon="beacon", modules=(), standing=(),
                  keep_off=frozenset(), name="beacons", catalog=None) -> Cover:
    """Lay beacons. ``wants`` is {machine key: number of beacons asked for it}."""
    # STUB: the prototype's beacons.cover
    # TEST: Q4 each target is in the effect area of as many beacons as asked
    raise NotImplementedError


def check_beacons(layout, wants, *, catalog=None) -> tuple:
    """The same findings from a layout as it stands (Q11)."""
    # STUB: the prototype's beacons.check
    # TEST: Q8 no finding is about beacons not being joined
    raise NotImplementedError

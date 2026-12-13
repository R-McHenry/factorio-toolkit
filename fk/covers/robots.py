"""``cover robots``: roboports (Q1, Q4, Q5, Q7, Y12).

Two modes, and the player names one (Q5): ``logistic`` puts every logistic chest and logistic
gate among the targets in a roboport's logistic area; ``build`` puts every target in a
roboport's construction area. A robot cover is one logistic network (Q7).
"""
from __future__ import annotations

from ..report import Misuse
from .result import Cover

__all__ = ["cover_robots", "check_robots", "MODES"]

MODES = ("logistic", "build")


def _mode(mode):
    if mode not in MODES:
        raise Misuse(f"cover robots takes a mode: {' or '.join(MODES)}")   # Q5
    return mode


def cover_robots(layout, mode=None, targets=None, *, roboport="roboport", standing=(),
                 keep_off=frozenset(), name="robots", catalog=None) -> Cover:
    """Lay roboports for ``mode``. ``standing`` roboports are worked around and counted (Q3)."""
    _mode(mode)
    # STUB: the prototype's robots.ports / minimal
    # TEST: Q5 a call with neither mode is an error that lists both
    # TEST: Q7 every roboport joins the others through logistic areas that touch
    raise NotImplementedError


def check_robots(layout, mode=None, targets=None, *, catalog=None) -> tuple:
    """The same findings from a layout as it stands (Q11). An entity with a condition on the
    logistic network is a target of the logistic mode (Y12)."""
    _mode(mode)
    # STUB: the prototype's robots.check / check_reach / check_gates
    # TEST: Y12 an entity with a logistic condition is reported as needing logistic cover
    raise NotImplementedError

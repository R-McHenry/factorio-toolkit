"""``cover power``: poles (Q1, Q4, Q6, Q12, M31, Y13).

A power cover is one electric network for each power net id it is given (M26). Every pole of one
id joins the others of that id through poles of the cover or through standing poles the player
passes in; poles of different ids are never joined, and the layout's copper wires say so (Y13).
A power port of a switch is served by a copper wire from a pole of that port's power net to that
side of the switch; the poles of a switch's two sides are not joined to each other and may stand
within reach of each other (Q12, Y14).
"""
from __future__ import annotations

from .result import Cover

__all__ = ["cover_power", "check_power"]


def cover_power(layout, targets=None, *, ids=None, pole="small-electric-pole", standing=(),
                switches=(), keep_off=frozenset(), name="power", catalog=None) -> Cover:
    """Lay poles so every target that runs on electricity is in a pole's supply area (Q4).

    ``targets``: entity keys to serve (default: every entity of ``layout``). ``ids``: {entity
    key: power net id} (``Design.power`` through ``fk.design.power.id_of_entity``; default: one
    id). ``standing``: keys of poles in ``layout`` that are worked around and counted as serving,
    never moved or removed (Q3, S3). ``switches``: ((switch key, connector, power net id), ...)
    for Q12. ``keep_off``: cells to lay nothing on (Z5).
    """
    # STUB: the prototype's cover.cover_power / cover_power_units and domains.cover_domains,
    # one network for each id; copper WireRec rows for every joined pair of one id
    # TEST: Q1 the result holds only its own entities; the input layout is unchanged
    # TEST: Q6 one network per id; poles of different ids are not joined
    # TEST: Q12 a switch's two sides are served and not joined
    # TEST: M31 the cover takes the power net ids as input
    raise NotImplementedError


def check_power(layout, targets=None, *, ids=None, switches=(), catalog=None) -> tuple:
    """The same findings from a layout as it stands, whatever laid it (Q11, B10)."""
    # STUB: the prototype's cover.check_power / power.check
    # TEST: Q10 Q11 an unserved target, a pole that serves nothing, a split network with its parts
    raise NotImplementedError

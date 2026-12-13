"""The ``asks`` step: a design -> its ask table (A1-A9).

- A2: figures are taken at nominal machine speed (``fk.asks.nominal``).
- A5: ``rate=`` on a consumer is its figure; on a driver it is what the connection supplies.
  Where a net crosses from one module to another the port on each side has its own figure; the
  toolkit does not reconcile them.
- A6: every connection has a figure, written or derived by policy. An intermittent connection
  states its rate, is owed it alone, and is left out of the net's total. ``rate=0`` means only
  joining is owed.
- A8: the table is the same whether a unit is later judged alone or in place: it is computed for
  the whole design, once.
- A9: a consumer with no figure that shares its net with other consumers is reported, with the
  advice to write ``rate=``, and is owed joining only.
"""
from __future__ import annotations

from . import policy as _policy
from .table import AskTable

__all__ = ["asks"]


def asks(design, *, policy=_policy.automatic, catalog=None, not_flowing=()) -> AskTable:
    """The ask table of a design."""
    # STUB: for each net: gather each connection's own rate (written, else its port's, else
    # nominal), call the policy, make the rows and the net's total; report A9
    # TEST: A1 a figure is a capacity requirement: it does not change with what else is routed
    # TEST: A5 the two sides of a module crossing keep their own figures
    # TEST: A6 every connection has a row; an intermittent one is outside the total
    # TEST: A8 a unit judged alone and in place is graded against the same rows
    # TEST: A9 the report names the consumer and advises rate=
    raise NotImplementedError

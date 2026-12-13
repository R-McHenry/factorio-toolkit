"""fk.asks: the ask table (SPEC parts 5 and 11).

- ``table``    ``AskTable``: a figure for each connection and a total for each net (A3)
- ``nominal``  what a machine needs and makes at nominal speed (A2)
- ``policy``   the automatic ask, a default policy a script may replace (P1, T2)
- ``step``     the ``asks`` step: design -> ask table, computed once, before routing (A3)

An ask is a requirement on capacity, not a prediction of flow (A1).
"""
from .table import AskRow, AskNet, AskTable
from .step import asks

__all__ = ["AskRow", "AskNet", "AskTable", "asks"]

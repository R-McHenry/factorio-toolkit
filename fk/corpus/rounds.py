"""The rounds of increasing effort (C6, P2).

The corpus is routed in a few rounds. A design passes at the first round that meets its asks,
and the result records which round that was.
"""
from __future__ import annotations

from ..router.options import Effort, Options, Scoped

__all__ = ["ROUNDS"]

#: each round's router options, in order
ROUNDS = (
    Options(effort=Scoped(Effort())),                                        # inserters only (P2)
    Options(effort=Scoped(Effort(lanes=True, ground=True))),
    Options(effort=Scoped(Effort(lanes=True, ground=True, width=True))),
    Options(effort=Scoped(Effort(lanes=True, ground=True, width=True,
                                 tier=("fast-transport-belt", "express-transport-belt")))),
)

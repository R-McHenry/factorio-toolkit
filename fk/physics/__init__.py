"""fk.physics: the lane rules, each measured in the game (F1).

``lanephys`` is the one table. The judge reads it (``fk.judge.lanes``), the router reads it
(``fk.router.carried``), and the Rust kernel is handed it at import. Rates of belts, inserters
and pumps are not here: they come from the game's data (F2, ``fk.facts.rates``).
"""
from . import lanephys

__all__ = ["lanephys"]

# TEST: F1 each row of SPEC's lane table against lanephys: straight, turn, underground,
#       splitter, side-load, side of an underground, inserter drops, pick-up, drill drop
# TEST: F1 the kernel's table equals lanephys.table() entry for entry
# TEST: F2 no rate constant is written in fk outside fk.facts

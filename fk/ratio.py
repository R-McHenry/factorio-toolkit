"""The ratio calculator (K24, A2, M11).

It answers, for an item and a rate, the machines and raw inputs it takes, with every machine at
full speed. A build script may call it to fill a parameter (``elaborate(source,
params={"columns": ratio(...).machines["iron-gear-wheel"]})``); the toolkit itself never picks
a value (M11).
"""
from __future__ import annotations

from dataclasses import dataclass

from .report import Result

__all__ = ["RatioRow", "Ratio", "ratio"]


@dataclass(frozen=True)
class RatioRow:
    item: str
    recipe: str
    machine: str
    count: float                    # machines at full speed; a script rounds it (M10)
    rate: float                     # items per second made


@dataclass(frozen=True)
class Ratio(Result):
    item: str = ""
    rate: float = 0.0
    rows: tuple = ()                # (RatioRow, ...), the item first
    raw: tuple = ()                 # ((raw item, items per second), ...)

    @property
    def machines(self) -> dict:
        return {r.item: r.count for r in self.rows}


def ratio(item: str, rate: float, *, machines=None, modules=None, recipes=None, raw=(),
          catalog=None) -> Ratio:
    """The machines and raw inputs ``rate`` items per second of ``item`` takes.

    ``machines``: {recipe category or recipe: machine name}; ``modules``: {machine or recipe:
    (module names)}; ``recipes``: {item: recipe} where an item has several; ``raw``: items to
    treat as raw inputs.
    """
    # STUB: the prototype's plan.plan
    # TEST: K24 every machine is counted at full speed (A2)
    raise NotImplementedError

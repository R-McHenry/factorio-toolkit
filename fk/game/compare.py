"""Comparing a game with a layout (X7-X9, Y17).

A comparison lists three things as data: what is in the game and not in the layout, what is in
the layout and not in the game, and what stands in both with other settings or wires. A
difference in the game and not in the layout says whether the record has it (X17). Each
difference can be resolved either way, and each way is a call (X8).
"""
from __future__ import annotations

from dataclasses import dataclass

from ..report import Result

__all__ = ["Diff", "Comparison", "compare", "to_source", "to_game", "to_literal", "from_literal",
           "as_module"]


@dataclass(frozen=True)
class Diff:
    kind: str                       # "game-only" | "layout-only" | "differs"
    cell: tuple
    name: str
    key: str | None = None
    recorded: bool | None = None    # game-only: does the record have it (X17)?
    fields: tuple = ()              # differs: ((field, layout value, game value), ...); wires too


@dataclass(frozen=True)
class Comparison(Result):
    game_only: tuple = ()
    layout_only: tuple = ()
    differs: tuple = ()


def compare(reading, layout, *, at=(0, 0, 0), record=None, catalog=None) -> Comparison:
    """The three lists."""
    # STUB: from the prototype's sense.sense / paste.classify / settings.drifts / wires.plan;
    # copper wires the layout lacks are listed (Y17, fk.circuits.copper.extra_wires)
    # TEST: X7 the three lists; a game-only row says whether the record has it
    raise NotImplementedError


def to_source(diff: Diff, reading, source_path: str):
    """Resolve a difference the game's way: the game's side written into source (X8). Returns
    the lines changed."""
    # STUB: from the prototype's adopt.propose / write_proposals
    raise NotImplementedError


def to_game(diff: Diff, game, layout, **kw):
    """Resolve a difference the layout's way: the layout's side written into the game (X8), by
    the calls of ``fk.game.write``."""
    # STUB
    # TEST: X8 each difference resolves either way and compares clean afterwards
    raise NotImplementedError


def to_literal(reading, path: str) -> str:
    """A reading as a Literal file (X9, L4)."""
    # STUB: entity lines through fk.layout.text
    raise NotImplementedError


def from_literal(path: str):
    """A Literal file back to a layout, without change (X9)."""
    # STUB
    raise NotImplementedError


def as_module(reading, name: str) -> str:
    """A starting point for source (X9): ``.fk`` text of a module holding the Literal, with
    ports where the found nets cross its edge."""
    # STUB
    # TEST: X9 reading -> Literal -> reading is unchanged; the module's ports are where found nets cross
    raise NotImplementedError

"""Writing a game: the paste and the named calls (X10-X16, W1, K17, Y14, Y15).

These functions are the only writes of a game (W1). Each takes a ``Game`` (live, planner or
oracle: the same calls, K13), returns what it changed as data, and is logged with its call and
its tick (X16). No write registers a handler or a command, and every call takes seconds at most
(X15): nothing reacts in the game after a write (Y15). Each is also a command and a plan action
with the same words (K17).
"""
from __future__ import annotations

from dataclasses import dataclass

from ..report import Result

__all__ = ["Changed", "paste", "remove", "place", "turn", "set_recipe", "set_request",
           "add_wire", "cut_wire", "upgrade", "research", "decon", "lua", "ACTIONS"]


@dataclass(frozen=True)
class Changed(Result):
    """What a write changed (X16)."""
    call: str = ""
    tick: int = 0
    laid: tuple = ()                # ((cell, name, key), ...) laid as entities or ghosts
    removed: tuple = ()             # ((cell, name), ...)
    changed: tuple = ()             # ((cell, name, field, old, new), ...)
    wires: tuple = ()               # wires added or cut


def paste(game, layout, at=(0, 0, 0), *, name: str = "", ghosts: bool = True,
          catalog=None) -> Changed:
    """The only write of a layout (X10). It lays what the layout has and removes only what
    stands on those cells; it removes nothing for being absent from the layout (X11).

    Poles are laid with the layout's copper wires and every pole within reach listed (Y13,
    Y14, ``fk.circuits.copper.paste_set``). The record is updated (X17). ``name`` names the
    action for a plan (K16).
    """
    # STUB: from the prototype's apply.paste_blueprint / link.lua_paste: one read of the
    # layout's box, blueprint through fk.layout.blueprint, build_blueprint with the force's
    # ghosts or direct build on the planner (K13 free placement)
    # TEST: X10 after a paste nothing outside the layout's cells changed
    # TEST: X16 the result lists what changed and writes.jsonl has the call and tick
    raise NotImplementedError


def remove(game, *, area=None, entities=None, comparison=None, dropped_from=None,
           catalog=None) -> Changed:
    """Removal (X11): by ``area``, by a list of ``entities`` ((cell, name) rows), by a
    ``comparison``'s "not in the layout" list, or everything the record has that the layout
    ``dropped_from`` no longer holds. Exactly one is given."""
    # STUB
    # TEST: X11 each of the four ways
    raise NotImplementedError


def decon(game, *, area=None, entities=None) -> Changed:
    """Order out (mark for deconstruction) rather than remove at once: the plan word ``decon``
    (K3)."""
    # STUB
    raise NotImplementedError


def place(game, name: str, cell, d: int = 0, *, attrs=None, catalog=None) -> Changed:
    """Direct placement (X12): an entity by name at a cell, for what a blueprint does not lay.
    A pole placed this way joins nothing by itself: the write lists the poles in reach with the
    layout's wires (Y14)."""
    # STUB
    raise NotImplementedError


def turn(game, cell, name: str, d: int) -> Changed:
    """Turn an entity (X13)."""
    # STUB
    raise NotImplementedError


def set_recipe(game, cell, name: str, recipe: str) -> Changed:
    """Set a recipe (X13)."""
    # STUB
    raise NotImplementedError


def set_request(game, cell, name: str, requests) -> Changed:
    """Set a logistic request (X13)."""
    # STUB
    raise NotImplementedError


def add_wire(game, a, b, colour: str) -> Changed:
    """Add a wire between two entities (X13): red, green or copper."""
    # STUB
    raise NotImplementedError


def cut_wire(game, a, b, colour: str) -> Changed:
    """Cut a wire (X13, Y17)."""
    # STUB
    raise NotImplementedError


def upgrade(game, cell, name: str, to: str) -> Changed:
    """Order an upgrade (X13)."""
    # STUB
    raise NotImplementedError


def research(game, techs) -> Changed:
    """Queue research (X13)."""
    # STUB
    raise NotImplementedError


def lua(game, code: str) -> Changed:
    """Generic Lua, for actions no named call covers (X14). Run once; it may register nothing
    (X15: text that calls script.on_* or commands.add_* is refused as a misuse)."""
    # STUB
    # TEST: X15 Lua that registers a handler or a command is refused
    raise NotImplementedError


#: the write calls by the word a command and a plan use (K17)
ACTIONS = {"paste": paste, "place": place, "remove": remove, "decon": decon, "turn": turn,
           "recipe": set_recipe, "request": set_request, "wire": add_wire, "cut": cut_wire,
           "upgrade": upgrade, "research": research, "game": lua}

# TEST: X12 X13 X14 each named call changes what it says and returns it
# TEST: K17 every plan action word is a command of fk.cli with the same words

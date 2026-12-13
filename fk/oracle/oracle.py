"""The oracle (O1-O5).

It starts as a bare world (the ``fk-oracle`` scenario). The test, written in code, supplies each
driver at its written rate, or freely where it has none; at a consumer the sink takes up to the
connection's ask. An intermittent connection is tested alone at its rate; with ``rate=0`` the
sink takes only enough to show it is joined (O2).

Inside the oracle a script may do four things: place layouts, set supply and sinks at declared
connections, advance time, and measure through toolkit calls. It may not run its own Lua; a
reading that is missing is added to the toolkit as a call (O3). Time is counted in game ticks:
the same layout, test, tick count and game version give the same result (O4). A measurement has
the judge table's shape: asked against got, for each connection (O5).
"""
from __future__ import annotations

from dataclasses import dataclass

from ..report import Result

__all__ = ["OracleError", "Measurement", "Oracle", "measure"]


class OracleError(RuntimeError):
    """The oracle could not start or lost its game."""


@dataclass(frozen=True)
class Measurement(Result):
    """Asked against got for each connection (O5): ``rows`` are ``fk.judge.table.JudgeRow``
    values whose ``together`` (or ``alone``, for an intermittent connection) is measured."""
    rows: tuple = ()
    ticks: int = 0
    game_version: str = ""
    unmoved: tuple = ()             # Lua mode: connections the script cannot move items for (O7)


class Oracle:
    """A private game for one test. A context manager: the game is destroyed on exit (O1)."""

    def __init__(self, *, factorio=None, port=None):
        # STUB: the prototype's oracle.Oracle: a headless server from the fk-oracle scenario in a
        # temporary folder, RCON through fk.game.link
        raise NotImplementedError

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.destroy()

    def destroy(self):
        """Stop the game and delete everything it wrote (O1)."""
        raise NotImplementedError

    # -- the four things a script may do (O3) ---------------------------------------------------

    def place(self, layout, x: int = 0, y: int = 0, rot: int = 0):
        """Place a layout, built and powered."""
        raise NotImplementedError

    def supply(self, design, table, port: str, rate: float | None = None):
        """Supply a driver at its written rate, or freely where it has none (O2)."""
        raise NotImplementedError

    def sink(self, design, table, port: str, rate: float | None = None):
        """A sink at a consumer that takes up to the connection's ask (O2)."""
        raise NotImplementedError

    def advance(self, ticks: int):
        """Advance time by game ticks (O4)."""
        raise NotImplementedError

    def measured(self, design, table) -> Measurement:
        """What each connection took or gave since the last reset, as rates (O5)."""
        raise NotImplementedError

    def reading(self, area):
        """The one read of a game (X1), on the oracle."""
        raise NotImplementedError


def measure(design, layout, table, *, ticks: int = 3600, warmup: int = 1800,
            factorio=None) -> Measurement:
    """The standard test of a routed layout (O2): place it, supply every driver, sink every
    consumer, run, measure; then each intermittent connection alone."""
    # STUB: with Oracle() as o: place, supply/sink each row of the table, advance, measured;
    # then one more run for each intermittent connection with the other sinks closed
    # TEST: O1 nothing of the oracle exists after the call
    # TEST: O2 drivers at their written rates or free; sinks capped at the ask; intermittent alone
    # TEST: O3 Oracle has no call that takes Lua text
    # TEST: O4 two runs of the same layout, test and ticks give equal measurements
    raise NotImplementedError

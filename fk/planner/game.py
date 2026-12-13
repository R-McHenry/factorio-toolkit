"""The planner game (K10-K13).

A private game on the player's machine, started from the run's own map at its first tick. It
never touches the live game (K10). Time stands still in it except while a play moves it on; the
same save with the same actions gives the same game (K11). A save state is named, and can be
saved, loaded and listed (K12). Every write and read of part 18 works on it by the same calls;
the planner adds only time control, save states and free placement (K13).
"""
from __future__ import annotations

from ..game.game import Game

__all__ = ["PlannerGame", "start"]


class PlannerGame(Game):
    kind = "planner"

    # -- time control (K11) ------------------------------------------------------------------

    def run_to(self, tick: int):
        """Move time on to ``tick`` and stop."""
        # STUB: from the prototype's sim.Sim
        raise NotImplementedError

    def speed(self, factor: float):
        raise NotImplementedError

    # -- save states (K12) ---------------------------------------------------------------------

    def save(self, name: str):
        raise NotImplementedError

    def load(self, name: str):
        raise NotImplementedError

    def saves(self) -> tuple:
        raise NotImplementedError

    # -- free placement (K13) ------------------------------------------------------------------

    #: a paste or place on the planner builds at once, at no cost, when asked
    free = True

    def stop(self):
        """Stop the planner game's process."""
        raise NotImplementedError


def start(folder: str, *, map_file: str | None = None, factorio=None) -> PlannerGame:
    """Start the planner from the run's own map at its first tick (K10)."""
    # STUB: from the prototype's sim.game_run / game_argv: a headless server on a local port in
    # <folder>/planner, paused
    # TEST: K10 the live game's save and process are untouched by a play
    # TEST: K11 the same save and actions give the same game (compare two readings)
    # TEST: K12 save, load and list by name
    # TEST: K13 fk.game.read and every fk.game.write call run on a PlannerGame unchanged
    raise NotImplementedError

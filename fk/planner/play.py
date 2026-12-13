"""A play of a plan (K1-K4, K6, K7, K9).

The scheduler is pure: it is given looks (what the game read at a time) and says what to do. The
game is moved by ``fk.planner.game``; the live game is driven by the same actions as commands
(K17).

- An action acts as soon as it starts and is then done; a trigger is done the first time it
  acts, and with ``repeat`` goes on acting; ``when`` is done once its condition holds; ``at``
  once the game is at that time, at once if it is past it; ``at +TIME`` that long after it
  starts. Done means has acted: a paste is done when it is pasted, not when it is built (K3).
- A trigger in a ``[ ]`` block acts once the item before it is done and its own condition holds
  (K4).
- The game is looked at every 10 game seconds while a started statement waits on a condition,
  and at each ``at`` time; when nothing waits, time runs on without a look. At a look the
  started statements are read in the file's order until none more is done, so what a look does
  starts what waits on it in the same look; after an action the game is read again for the
  statements read after it (K7).
- The play ends at its ``end`` line's time; with none, at the first look that finds every
  statement done; a ``stop`` action and ``fk sim stop`` end it at once (K6).
- However it ends, each statement never done gets a line: a condition's last look, an ``at``
  whose time did not come, or the line a statement that never started waits on (K9).
"""
from __future__ import annotations

from dataclasses import dataclass

__all__ = ["LOOK_TICKS", "State", "Play", "play", "undone_lines"]

LOOK_TICKS = 600        # K7: every 10 game seconds


@dataclass
class State:
    """One statement's state in a play."""
    item: object
    place: tuple                    # its place in the blocks: the indices from the file's block
    started: int | None = None      # tick
    done: int | None = None
    last_look: tuple = ()           # a condition's tests with what the game read (K9)
    waits_on: int | None = None     # the line of the item it waits on


class Play:
    """The scheduler of one play."""

    def __init__(self, plan, start_tick: int):
        # STUB: flatten the blocks into States; start everything K1/K2 says starts at once
        raise NotImplementedError

    def next_look(self, now: int) -> int | None:
        """The tick of the next look: 10 game seconds on while something waits on a condition,
        the next ``at`` time, the end; None when time may run on to the end (K7)."""
        raise NotImplementedError

    def look(self, now: int, read, act) -> bool:
        """One look (K7). ``read()`` reads the game; ``act(action)`` performs an action and
        returns what it changed. Returns True when the play has ended (K6)."""
        raise NotImplementedError

    def ended(self, now: int) -> bool:
        raise NotImplementedError


def undone_lines(play_: Play) -> tuple:
    """A line for each statement never done (K9)."""
    # STUB
    raise NotImplementedError


def play(plan, game, *, record=None, resume: bool = True, echo=None):
    """Play a plan on the planner. Returns the play's ``fk.planner.record.PlayRecord``."""
    # STUB: checkpoints.resume_point; loop: game.run_to(next_look); Play.look with
    # fk.game.read and fk.game.write.ACTIONS; record rows; checkpoints.save; undone_lines
    # TEST: K3 done means has acted; K4 a trigger in [ ] waits for the item before it
    # TEST: K6 the three ways a play ends
    # TEST: K7 a look's action starts what waits on it in the same look
    # TEST: K9 each statement never done gets its line
    raise NotImplementedError

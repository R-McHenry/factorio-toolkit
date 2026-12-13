"""``Game``: a handle on one game (K13, K17, X15, X16).

The live game, the planner and the oracle are each a ``Game``: every read and write of part 18
works on each by the same calls (K13). The handle holds the link, the surface, the folder where
the record is kept (X17) and the log of writes (X16). It holds no layout and no design.
"""
from __future__ import annotations

import os

__all__ = ["Game", "open_game"]


class Game:
    """One game the toolkit can read and write."""

    #: "live", "planner" or "oracle"
    kind = "live"

    def __init__(self, rcon, folder: str, surface: str = "nauvis", force: str = "player"):
        self.rcon = rcon
        self.folder = folder            # the game folder: the record and the write log live here
        self.surface = surface
        self.force = force

    def lua(self, code: str) -> str:
        """Send Lua to the game. Used by ``fk.game.read``, ``fk.game.write`` and
        ``fk.terrain.read``, and by nothing else."""
        return self.rcon.lua(code)

    def tick(self) -> int:
        """The game's tick now."""
        # STUB
        raise NotImplementedError

    def version(self) -> str:
        # STUB
        raise NotImplementedError

    def log(self, call: str, args, changed, tick: int):
        """Append one write to the log: its call, its arguments, what it changed, its tick
        (X16)."""
        import json
        os.makedirs(self.folder, exist_ok=True)
        with open(os.path.join(self.folder, "writes.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"tick": tick, "call": call, "args": args, "changed": changed},
                               default=str) + "\n")


def open_game(folder: str, *, host=None, port=None, password=None, surface="nauvis") -> Game:
    """The live game of a game folder: its link settings are in ``<folder>/game.json`` or the
    arguments."""
    # STUB
    raise NotImplementedError

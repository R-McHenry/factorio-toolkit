"""``Game``: a handle on one game (K13, K17, X15, X16).

The live game, the planner and the oracle are each a ``Game``: every read and write of part 18
works on each by the same calls (K13). The handle holds the link, the surface, the folder where
the record is kept (X17) and the log of writes (X16). It holds no layout and no design.

A game folder holds ``game.json`` (``{"host", "port", "password", "surface"}``, and optionally
``"force"``, ``"script_output"``, ``"kind"``, ``"free"``), ``record.jsonl`` (X17) and
``writes.jsonl`` (X16).
"""
from __future__ import annotations

import json
import os

from . import link

__all__ = ["Game", "open_game"]


class Game:
    """One game the toolkit can read and write."""

    kind = "live"
    free = False
    #: the game's script-output folder, where a long answer lands as a file; a subclass may make
    #: it a property (the planner's)
    script_output = None

    def __init__(self, rcon, folder: str, surface: str = "nauvis", force: str = "player", *,
                 kind: str | None = None, free: bool | None = None):
        self.rcon = rcon
        self.folder = folder            # the game folder: the record and the write log live here
        self.surface = surface
        self.force = force
        # "live", "planner" or "oracle"; ``free`` is true where entities are built at once instead
        # of as ghosts: the planner (K13). A subclass may set either as a class attribute.
        self.kind = kind if kind is not None else getattr(type(self), "kind", "live")
        self.free = bool(free) if free is not None else bool(getattr(type(self), "free", False))

    def lua(self, code: str) -> str:
        """Send Lua to the game. Used by ``fk.game.read``, ``fk.game.write`` and
        ``fk.terrain.read``, and by nothing else."""
        return self.rcon.lua(code)

    def read_output(self, code: str, tag: str, what: str = "read"):
        """Run Lua that writes ``fk/<tag>.json`` into script-output and replies with a count;
        the file's JSON."""
        return link.read_output(self.rcon, code, tag, what, base=self.script_output)

    def tick(self) -> int:
        """The game's tick now."""
        return int(self.rcon.lua("rcon.print(game.tick)").strip())

    def version(self) -> str:
        """The base game's version."""
        return self.rcon.lua("rcon.print(script.active_mods['base'])").strip()

    def log(self, call: str, args, changed, tick: int):
        """Append one write to the log: its call, its arguments, what it changed, its tick
        (X16)."""
        os.makedirs(self.folder, exist_ok=True)
        with open(os.path.join(self.folder, "writes.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"tick": tick, "call": call, "args": args, "changed": changed},
                               default=str) + "\n")

    def close(self):
        self.rcon.close()


def open_game(folder: str, *, host=None, port=None, password=None, surface=None,
              script_output=None) -> Game:
    """The live game of a game folder: its link settings are in ``<folder>/game.json`` or the
    arguments (an argument wins)."""
    cfg = {}
    path = os.path.join(folder, "game.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            cfg = json.load(f)
    host = host or cfg.get("host") or "127.0.0.1"
    port = int(port or cfg.get("port") or 27015)
    password = cfg.get("password", "") if password is None else password
    rcon = link.connect(host, port, password, script_output or cfg.get("script_output"))
    game = Game(rcon, folder, surface or cfg.get("surface") or "nauvis",
                cfg.get("force") or "player", kind=cfg.get("kind", "live"),
                free=bool(cfg.get("free", False)))
    game.script_output = rcon.script_output
    return game

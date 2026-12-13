"""The RCON link to a game.

One connection, one call at a time: Lua text in, the answer's text out. Every call takes
seconds at most (X15); a long answer is written by the game to a file under script-output and
read from there. Nothing here knows what a call means.
"""
from __future__ import annotations

__all__ = ["LinkError", "Rcon", "connect", "lua_one_line"]


class LinkError(RuntimeError):
    """The game did not answer, or answered with an error."""


class Rcon:
    """An RCON connection."""

    def __init__(self, host: str, port: int, password: str, timeout: float = 10.0):
        # STUB: the prototype's link.Rcon
        raise NotImplementedError

    def command(self, text: str) -> str:
        raise NotImplementedError

    def lua(self, code: str) -> str:
        """Run Lua once as a silent console command and return what it printed. Nothing is
        registered and nothing is kept in storage (X15)."""
        raise NotImplementedError

    def close(self):
        raise NotImplementedError


def connect(host: str = "127.0.0.1", port: int = 27015, password: str = "") -> Rcon:
    return Rcon(host, port, password)


def lua_one_line(code: str) -> str:
    """Lua with comments stripped and lines joined, as a console command takes it."""
    # STUB: the prototype's link.lua_one_line
    raise NotImplementedError

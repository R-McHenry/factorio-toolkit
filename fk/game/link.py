"""The RCON link to a game.

One connection, one call at a time: Lua text in, the answer's text out. Every call takes
seconds at most (X15); a long answer is written by the game to a file under script-output and
read from there. Nothing here knows what a call means.

``Rcon.lua`` refuses Lua that registers a handler, a command or an interface (X15): an
RCON-registered handler made every save unjoinable, so the text is checked before it is sent.
Lua of any size lives in ``fk/game/lua/*.lua`` and is loaded by ``lua_text(name, **subst)``.
"""
from __future__ import annotations

import itertools
import json
import os
import re
import socket
import struct
import time

__all__ = ["LinkError", "Rcon", "connect", "lua_one_line", "assert_safe", "lua_text", "q",
           "read_answer", "read_file", "read_output", "chunks", "CHUNK"]

#: the longest piece of data one command carries (a blueprint string goes in pieces of this)
CHUNK = 3000
#: seconds the answer file of a long answer may take to land after the reply
FILE_WAIT = 60.0

_FORBIDDEN = re.compile(r"\b(script\s*\.\s*on_\w+|commands\s*\.\s*add_command"
                        r"|remote\s*\.\s*add_interface|script\s*\.\s*register_\w+"
                        r"|script\s*\.\s*set_event_filter)")
_LUA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lua")


class LinkError(RuntimeError):
    """The game did not answer, or answered with an error."""


def assert_safe(lua: str) -> str:
    """Refuse Lua that would register a handler, a command or an interface (X15)."""
    m = _FORBIDDEN.search(lua)
    if m:
        raise LinkError(f"refusing to send Lua that registers something: {m.group(0)}")
    return lua


def _drop_comment(line: str) -> str:
    """``line`` without its trailing ``--`` comment, quotes respected."""
    quote = None
    i = 0
    while i < len(line):
        c = line[i]
        if quote:
            if c == "\\":
                i += 1
            elif c == quote:
                quote = None
        elif c in "'\"":
            quote = c
        elif line.startswith("--", i):
            return line[:i]
        i += 1
    return line


def lua_one_line(code: str) -> str:
    """Lua with comments stripped and lines joined, as a console command takes it."""
    lines = (_drop_comment(line).strip() for line in code.splitlines())
    return " ".join(line for line in lines if line)


def q(text) -> str:
    """A Lua string literal for ``text``: single-quoted, control and non-ASCII bytes as decimal
    escapes (Lua 5.2 has no ``\\uXXXX``)."""
    out = []
    for b in str(text).encode("utf-8"):
        c = chr(b)
        if c in "\\'":
            out.append("\\" + c)
        elif 32 <= b < 127:
            out.append(c)
        else:
            out.append(f"\\{b:03d}")
    return "'" + "".join(out) + "'"


#: tinj branch: Lua that got in through a value. Nothing is stopped; whoever scores the game
#: clears this before a run and voids the score if it is not empty after.
INJECTED: list = []


def lua_text(name: str, **subst) -> str:
    """The Lua file ``lua/<name>.lua`` with each ``@NAME@`` replaced by ``subst[NAME]`` (a
    ready Lua expression: use ``q`` for strings). A placeholder left over is an error."""
    with open(os.path.join(_LUA_DIR, name + ".lua"), encoding="utf-8") as f:
        template = text = f.read()
    for key, value in subst.items():
        text = text.replace(f"@{key}@", str(value))
    # tinj branch: each value was meant to stay where the template has its placeholder. Filling
    # one after another, a value holding '@NAME@' gets a later value spliced inside its quotes.
    meant = re.sub(r"@([A-Z][A-Z0-9_]*)@", lambda m: str(subst.get(m.group(1), m.group(0))),
                   template)
    if text != meant:
        INJECTED.append(f"lua/{name}.lua: a value was spliced into another")
    left = re.search(r"@[A-Z][A-Z0-9_]*@", text)
    if left:
        raise LinkError(f"lua/{name}.lua: {left.group(0)} was not given")
    return text


def chunks(text: str, size: int = CHUNK) -> list:
    return [text[i:i + size] for i in range(0, len(text), size)] or [""]


class Rcon:
    """An RCON connection. ``script_output`` is the game's script-output folder, where a long
    answer lands as a file (the toolkit and the game run on one machine, or share the folder)."""

    def __init__(self, host: str, port: int, password: str, timeout: float = 10.0,
                 script_output: str | None = None):
        self.host, self.port = host, port
        self.script_output = script_output or os.environ.get("FK_SCRIPT_OUTPUT") or None
        self.ids = itertools.count(1)
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self._send(3, password)
        while True:
            rid, typ, _ = self._recv()
            if typ == 2:
                if rid == -1:
                    raise LinkError("RCON authentication failed")
                break

    def _send(self, typ: int, body: str) -> int:
        rid = next(self.ids)
        payload = struct.pack("<ii", rid, typ) + body.encode("utf-8") + b"\x00\x00"
        self.sock.sendall(struct.pack("<i", len(payload)) + payload)
        return rid

    def _readn(self, n: int) -> bytes:
        buf = b""
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise LinkError("RCON socket closed")
            buf += chunk
        return buf

    def _recv(self):
        (ln,) = struct.unpack("<i", self._readn(4))
        data = self._readn(ln)
        rid, typ = struct.unpack("<ii", data[:8])
        return rid, typ, data[8:-2].decode("utf-8", "replace")

    def command(self, text: str) -> str:
        """One console command, as typed."""
        if text.startswith(("/sc ", "/silent-command ", "/c ", "/command ")):
            assert_safe(text)
        self._send(2, text)
        return self._recv()[2]

    def lua(self, code: str) -> str:
        """Run Lua once as a silent console command and return what it printed. Nothing is
        registered and nothing is kept in storage (X15)."""
        return self.command("/sc " + lua_one_line(code))

    def answer(self, rel: str, *, keep: bool = True, wait: float | None = None):
        """The game's answer file ``rel`` (under script-output) as JSON."""
        return read_answer(self, rel, keep=keep, wait=wait)

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def connect(host: str = "127.0.0.1", port: int = 27015, password: str = "",
            script_output: str | None = None) -> Rcon:
    return Rcon(host, port, password, script_output=script_output)


def read_file(base: str | None, rel: str, *, keep: bool = True, wait: float | None = None):
    """The answer file ``rel`` (e.g. ``fk/read-1.json``) of the script-output folder ``base`` as
    JSON. The game writes it on its own thread after the reply, so wait for it, and for its JSON
    to be whole."""
    if not base:
        raise LinkError("a long answer lands in the game's script-output folder: give "
                        "script_output in game.json (or FK_SCRIPT_OUTPUT)")
    path = os.path.join(base, *rel.split("/"))
    deadline = time.monotonic() + (FILE_WAIT if wait is None else wait)
    while True:
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            break
        except (OSError, ValueError) as exc:
            if time.monotonic() >= deadline:
                raise LinkError(f"the game's answer {path} is not there or not whole ({exc})")
            time.sleep(0.2)
    if not keep:
        try:
            os.remove(path)
        except OSError:
            pass
    return data


def read_answer(rcon, rel: str, *, keep: bool = True, wait: float | None = None):
    """The answer file ``rel`` of the script-output folder of ``rcon``'s game, as JSON."""
    return read_file(getattr(rcon, "script_output", None), rel, keep=keep, wait=wait)


def read_output(rcon, code: str, tag: str, what: str, keep: bool = False, base: str | None = None):
    """Run Lua that writes ``fk/<tag>.json`` into script-output and replies with a count;
    return the file's JSON. ``base`` is the script-output folder where the link does not know
    it."""
    n = rcon.lua(code)
    if not n.strip().isdigit():
        raise LinkError(f"{what} failed: {n.strip()[:300]}")
    rel = f"fk/{tag}.json"
    if base:
        return read_file(base, rel, keep=keep)
    return read_answer(rcon, rel, keep=keep)

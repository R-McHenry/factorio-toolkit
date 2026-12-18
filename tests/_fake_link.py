"""A fake game for the fk.game tests: no server, no socket.

``FakeGame`` is a ``fk.game.game.Game`` over a fake RCON. Every Lua text sent is kept in
``sent`` (and ``reads`` for the one read), so a test can check what each call sent (X15). The
answer of each call is scripted by the Lua file it comes from, recognised by that file's opening
comment: ``replies[kind]`` is a reply text, a JSON-able value, or a callable ``(code) -> reply``;
a ``Queue`` gives one reply per call. The read answers ``dump`` (a dict in the shape
``lua/read.lua`` writes: ``{tick, surface, rows, wires}``), or a callable ``(code) -> dict``.

Kinds: ``paste``, ``remove``, ``paste_entity``, ``edit``, ``carry``, ``research``, ``tick``,
``other``.
"""
from __future__ import annotations

import copy
import json
import tempfile

from fk.game.game import Game

MARKS = (("-- A paste (X10)", "paste"), ("-- Removal (X11)", "remove"),
         ("-- The paste of one entity (X12)", "paste_entity"),
         ("-- The named free actions", "edit"),
         ("-- Robots carry items", "carry"), ("-- Queue research", "research"))


def kind_of(code: str) -> str:
    for mark, kind in MARKS:
        if mark in code:
            return kind
    if code.strip() == "rcon.print(game.tick)":
        return "tick"
    return "other"


class Queue(list):
    """Replies given one per call, in order."""


class FakeRcon:
    def __init__(self, game):
        self.game = game
        self.closed = False

    def lua(self, code):
        return self.game._answer(code)

    def close(self):
        self.closed = True


def unq(lit: str) -> str:
    """The text of a Lua literal made by ``fk.game.link.q`` (its quotes taken off)."""
    i = 0
    b = bytearray()
    while i < len(lit):
        c = lit[i]
        if c == "\\" and lit[i + 1].isdigit():
            b.append(int(lit[i + 1:i + 4]))
            i += 4
        elif c == "\\":
            b.extend(lit[i + 1].encode())
            i += 2
        else:
            b.extend(c.encode())
            i += 1
    return b.decode("utf-8")


def json_args(code: str) -> list:
    """Every ``helpers.json_to_table('...')`` argument of a Lua text, decoded."""
    import re
    return [json.loads(unq(m.group(1)))
            for m in re.finditer(r"helpers\.json_to_table\('((?:[^'\\]|\\.)*)'\)", code)]


def ops_in(code: str):
    """The ops (or names) a Lua text carries as JSON: the first ``json_to_table`` argument."""
    got = json_args(code)
    return got[0] if got else None


def _edit_ok(code):
    """An edit reply: ``ok`` for every op the Lua carries."""
    ops = ops_in(code) or [None]
    return [{"r": "ok", "old": None} for _ in ops]


def storage_sim():
    """An ``other`` reply that keeps ``storage.fk_bp`` as the game would (a long blueprint is put
    there in pieces) and answers its length; ``state["bp"]`` is what is there (None: cleared)."""
    import re
    state = {"bp": None}

    def reply(code):
        m = re.match(r"storage\.fk_bp = storage\.fk_bp \.\. '([^']*)'", code)
        if m:
            state["bp"] += unq(m.group(1))
        else:
            m = re.match(r"storage\.fk_bp = '([^']*)'", code)
            if m:
                state["bp"] = unq(m.group(1))
            elif code.startswith("storage.fk_bp = nil"):
                state["bp"] = None
                return "cleared"
        if "rcon.print(#storage.fk_bp)" in code:
            return str(len(state["bp"] or ""))
        return ""
    reply.state = state
    return reply


class FakeGame(Game):
    def __init__(self, folder=None, *, free=False, tick=100, dump=None, replies=None,
                 surface="nauvis", force="player"):
        self._tmp = None
        if folder is None:
            self._tmp = tempfile.TemporaryDirectory(prefix="fk-fake-game-")
            folder = self._tmp.name
        super().__init__(FakeRcon(self), folder, surface, force, kind="live", free=free)
        self.now = tick
        self.dump = dump if dump is not None else {"tick": tick, "surface": surface,
                                                   "rows": [], "wires": []}
        self.replies = {"paste": {"built": 0, "revived": 0, "failed": 0, "filled": 0,
                                  "marked": []},
                        "remove": [], "paste_entity": {"ok": True}, "edit": _edit_ok,
                        "carry": {"ok": False, "why": "no reply scripted"},
                        "research": {"added": [], "failed": [], "queue": []},
                        "other": ""}
        self.replies.update(replies or {})
        self.sent = []          # every Lua text, in order
        self.reads = []         # the Lua of each read

    def cleanup(self):
        if self._tmp is not None:
            self._tmp.cleanup()

    def sent_of(self, kind):
        return [c for c in self.sent if kind_of(c) == kind]

    def _answer(self, code):
        self.sent.append(code)
        kind = kind_of(code)
        if kind == "tick":
            return str(self.now)
        r = self.replies.get(kind, "")
        if isinstance(r, Queue):
            r = r.pop(0) if r else ""
        if callable(r):
            r = r(code)
        if isinstance(r, str):
            return r
        return json.dumps(r)

    def read_output(self, code, tag, what="read"):
        self.sent.append(code)
        self.reads.append(code)
        d = self.dump(code) if callable(self.dump) else self.dump
        return copy.deepcopy(d)

    def log_rows(self):
        import os
        path = os.path.join(self.folder, "writes.jsonl")
        if not os.path.exists(path):
            return []
        with open(path, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]


def row(n, x, y, d=0, **more):
    """A read row as ``lua/read.lua`` writes it: ``n`` at game position (x, y)."""
    r = {"n": n, "x": x, "y": y, "d": d}
    r.update(more)
    return r


def dump(*rows, wires=(), tick=100, surface="nauvis"):
    return {"tick": tick, "surface": surface, "rows": list(rows), "wires": list(wires)}

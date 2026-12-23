"""Saving and resuming a play (K8), and how long what it saved is kept (K38).

A play from a ``from`` line saves checkpoints. A checkpoint's key is the ``from`` line and every
statement started by then: its place in the blocks, its words, and the content of the files it
read if it had acted. A rerun resumes from the newest checkpoint whose key the plan still gives,
at a tick not past its end; an edit to what had not started keeps it.

A checkpoint is a save state of the planner game named ``play-<12 hex of its key>`` and, beside
it in ``<folder>/checkpoints/``, ``<name>.json``: its key, tick, the play's start tick, the
statements' states and where the record so far is. The record's rows are written once for all the
checkpoints of a play, in a file of their own (``rows-<12 hex>.jsonl``): each checkpoint says how
much of that file it holds, and the file of a play that was resumed begins with what it resumed
from.

A checkpoint not used for ``LIFETIME`` is cleared as a later play of the folder starts. Used is
written, loaded or resumed from. No rows file is ever older than a checkpoint that names it.
"""
from __future__ import annotations

import json
import os
import re
import secrets
from dataclasses import dataclass

from ..compile import content
from .plan import pastes_entity

__all__ = ["Checkpoint", "Rows", "Kept", "key_at", "save", "resume_point", "used", "kept",
           "shared", "clear", "clear_old", "lifetime", "PREFIX", "LIFETIME"]

PREFIX = "play-"
#: how long a checkpoint is kept with no use, in seconds: of 94 plays that were resumed, none was
#: from a checkpoint over 12 hours old
LIFETIME = 24 * 3600
_NAME = re.compile(re.escape(PREFIX) + r"[0-9a-f]{12}")
_ROWS = re.compile(r"rows-[0-9a-f]{12}\.jsonl")
#: a checkpoint's file: its first members, a statement of its snapshot, and where its record
#: begins. A quote inside a string is escaped, so none is ever found in one
_HEAD = re.compile(rb'\{"key": "([0-9a-f]+)", "tick": (\d+), "start": (\d+)')
_STATE = re.compile(rb'\{"place": \[([\d, ]*)\], "started": (null|\d+), "done": (null|\d+)')
_RECORD = b', "record": ['
#: how many rows files one may go on from, one from another, before the rows are written whole
_DEEP = 32


@dataclass(frozen=True)
class Checkpoint:
    save: str                       # the save state's name
    key: str
    tick: int
    start_tick: int
    snapshot: list                  # fk.planner.play.Play.snapshot()
    record: object                  # fk.planner.record.PlayRecord so far


def _dir(folder):
    return os.path.join(folder, "checkpoints")


def item_at(plan, place):
    """The plan item at a place (the indices from the file's block; a trigger's item is index 0
    of it), with the chain of block kinds above it, or (None, ())."""
    node, kinds = plan.body, ["par"]
    for k in place:
        if hasattr(node, "items") and not hasattr(node, "do"):
            if k >= len(node.items):
                return None, ()
            node = node.items[k]
        elif hasattr(node, "do"):
            node = node.do
        else:
            return None, ()
        if hasattr(node, "items") and hasattr(node, "kind"):
            kinds.append(node.kind)
    return node, tuple(kinds)


def _files(item, base_dir):
    """The files an action reads: the layout of a paste or a comparison, a game call's
    ``--file``. The paste of one entity reads none."""
    word, args = getattr(item, "word", None), list(getattr(item, "args", ()))
    out = []
    if word in ("paste", "compare") and args and not (word == "paste" and pastes_entity(args)):
        out.append(args[0])
    got = [p if os.path.isabs(p) else os.path.join(base_dir, p) for p in out]
    if word == "game" and "--file" in args[:-1]:
        from .play import lua_file                  # a library Lua file is found as play finds it
        got.append(lua_file(base_dir, args[args.index("--file") + 1]))
    return got


def _file_key(path):
    try:
        return content.file_key(path)
    except OSError:
        return "?"


def _parts(plan, place, acted, base_dir) -> tuple:
    """What a started statement adds to the key."""
    item, kinds = item_at(plan, place)
    if item is None:
        return (f"{place}:gone",)
    return (f"{place}:{'/'.join(kinds)}:{getattr(item, 'text', '')}",
            *(_file_key(p) for p in (_files(item, base_dir) if acted else ())))


def _key(plan, entries, base_dir, known=None):
    """``entries``: (place, started, acted) for every statement of the play. ``known`` keeps what
    each statement adds, for the next of many keys made of one plan."""
    known = {} if known is None else known
    parts = [f"from {plan.start or ''}"]
    for place, started, acted in sorted(entries, key=lambda e: e[0]):
        if started:
            if (place, acted) not in known:
                known[place, acted] = _parts(plan, place, acted, base_dir)
            parts.extend(known[place, acted])
    return content.key(tuple(parts))


def key_at(plan, states, *, base_dir: str = ".") -> str:
    """The checkpoint key of a play's state: ``states`` are the play's statements
    (``Play.states()``)."""
    return _key(plan, [(tuple(s.place), s.started is not None, s.done is not None)
                       for s in states if s.kind not in ("seq", "par")], base_dir)


# -- the record's rows -----------------------------------------------------------------------------

def _tail(path) -> list:
    """The record rows of a checkpoint's file where they are few: what one holds that says where
    its rows are. Else ()."""
    with open(path, "rb") as f:
        f.seek(max(0, f.seek(0, os.SEEK_END) - 4096))
        _, mark, rows = f.read().rpartition(_RECORD)
    try:
        return json.loads(b"[" + rows.rstrip()[:-1]) if mark else ()
    except ValueError:                  # the end of a long list
        return ()


def _rows_files(path) -> list:
    """The rows files a checkpoint's file names, with how much of each, the newest first; [] for
    one that holds its rows itself, as they were written before."""
    from . import record as rec
    rows = _tail(path)
    return rec.kept_files(rows[0], os.path.dirname(path)) \
        if len(rows) == 1 and rows[0].get("row") == "kept" else []


class Rows:
    """The record's rows as the checkpoints of one play share them: a file that only grows. With
    ``resumed``, the ``Checkpoint`` the play goes on from, it names that one's rows and does not
    hold them again."""

    def __init__(self, folder: str, resumed=None):
        self._dir, self._path, self._size, self._held = _dir(folder), None, 0, None
        self._before, self._from = [], None         # the files gone on from, and their record
        if resumed is not None:
            try:
                self._before = _rows_files(os.path.join(self._dir, resumed.save + ".json"))
            except (OSError, ValueError):
                pass
            if len(self._before) >= _DEEP:
                self._before = []
            self._from = resumed.record if self._before else None

    def _whole(self) -> bool:
        """Whether every file is still there: another hand may have cleared them."""
        try:
            return all(os.path.getsize(p) >= n for p, n in
                       [*self._before, *([(self._path, self._size)] if self._held else [])])
        except OSError:
            return False

    def add(self, record) -> dict:
        """Write the rows made since the last call. Returns the row that stands for all of them."""
        from . import record as rec
        if not self._whole():
            self._before, self._from, self._held = [], None, None
        if self._held is None:
            os.makedirs(self._dir, exist_ok=True)
            self._path = os.path.join(self._dir, f"rows-{secrets.token_hex(6)}.jsonl")
            if self._before:
                with open(self._path, "w", encoding="utf-8", newline="\n") as f:
                    f.write(json.dumps(rec.kept_row(*self._before[0])) + "\n")
                self._held = rec.held(self._from)
        self._held = rec.keep(record, self._path, self._held)
        self._size = os.path.getsize(self._path)
        return rec.kept_row(self._path, self._size)

    def used(self):
        """Say that a checkpoint of these rows was written just now."""
        for path in (self._path, *(p for p, _n in self._before)):
            _touch(path)


# -- saving and resuming --------------------------------------------------------------------------

def save(game, plan, states, tick: int, folder: str, *, snapshot=None, record=None,
         start_tick: int = 0, base_dir: str = ".", rows: Rows | None = None) -> str:
    """Save a checkpoint: a save state of the planner game under its key, and its data beside
    it, its record in ``rows`` (default: a file for this one alone). Returns the save state's
    name."""
    key = key_at(plan, states, base_dir=base_dir)
    name = PREFIX + key[:12]
    game.save(name)
    os.makedirs(_dir(folder), exist_ok=True)
    rows = rows or Rows(folder)
    # the members' order is what _HEAD, _STATE and _RECORD go by
    data = {"key": key, "tick": int(tick), "start": int(start_tick), "save": name,
            "snapshot": snapshot or [],
            "record": [rows.add(record)] if record is not None else []}
    tmp = os.path.join(_dir(folder), name + ".json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(json.dumps(data))           # json.dump would do it in Python, far slower
    os.replace(tmp, os.path.join(_dir(folder), name + ".json"))
    if record is not None:
        rows.used()
    return name


def _entries(path) -> list:
    """(place, started, acted) of each statement of a checkpoint's file: found in its text, as
    there may be thousands of files to look through and the rest of one is not asked for."""
    with open(path, "rb") as f:
        data = f.read(1 << 20)
        while (end := data.find(_RECORD)) < 0:
            more = f.read(1 << 20)
            if not more:
                raise ValueError(f"{path} is no checkpoint")
            data += more
    return [(tuple([int(k) for k in place.split(b",")]) if place else (), started != b"null",
             done != b"null") for place, started, done in _STATE.findall(data, 0, end)]


def _newest_first(d) -> list:
    """(tick, start tick, key, path) of each checkpoint in ``d``."""
    out = []
    for f in sorted(os.listdir(d) if os.path.isdir(d) else ()):
        if f.startswith(PREFIX) and f.endswith(".json"):
            path = os.path.join(d, f)
            try:
                with open(path, "rb") as fh:
                    m = _HEAD.match(fh.read(256))
            except OSError:
                continue
            if m:
                out.append((int(m[2]), int(m[3]), m[1].decode(), path))
    return sorted(out, key=lambda c: -c[0])


def resume_point(plan, folder: str, *, base_dir: str = "."):
    """The newest checkpoint whose key the plan still gives, at a tick not past its end, or
    None."""
    from . import record as rec
    d, known = _dir(folder), {}
    for tick, start, key, path in _newest_first(d):
        if plan.end is not None and \
                tick > (start + plan.end[1] if plan.end[0] == "at+" else plan.end[1]):
            continue
        try:
            if _key(plan, _entries(path), base_dir, known) != key:
                continue
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            return Checkpoint(data["save"], key, tick, start, data["snapshot"],
                              rec.from_rows(data["record"], d))
        except (OSError, ValueError, KeyError):     # half gone, or no checkpoint
            continue
    return None


# -- how long they are kept (K38) -----------------------------------------------------------------

def lifetime() -> float:
    """How long a checkpoint is kept with no use, in seconds: ``LIFETIME``, or the hours that
    ``FK_CHECKPOINT_HOURS`` says. 0: for good."""
    said = os.environ.get("FK_CHECKPOINT_HOURS", "")
    try:
        return max(0.0, float(said) * 3600) if said else LIFETIME
    except ValueError:
        return LIFETIME


def _touch(path):
    try:
        os.utime(path)
    except OSError:
        pass


def used(folder: str, name: str):
    """Save state ``name`` is used: where it is a checkpoint, it is as young as one just saved."""
    if not _NAME.fullmatch(name):
        return
    path = os.path.join(_dir(folder), name + ".json")
    try:
        files = [p for p, _n in _rows_files(path)]
    except (OSError, ValueError):
        files = []
    for p in (path, os.path.join(_saves(folder), name + ".zip"), *files):
        _touch(p)


def _saves(folder):
    return os.path.join(folder, "planner", "write", "saves")


@dataclass(frozen=True)
class Kept:
    """A checkpoint as it is on disk, or a file of rows."""
    name: str
    used: float                     # when it was last used, seconds since 1970
    size: int                       # bytes; a checkpoint's without the rows it shares
    files: tuple                    # its paths, the one that says what it is first


def _dirs(folder):
    for d in (_dir(folder), _saves(folder)):
        try:
            with os.scandir(d) as entries:
                yield from sorted(entries, key=lambda e: e.name)
        except OSError:
            pass


def kept(folder: str) -> tuple:
    """The folder's checkpoints, the one used last first (``Kept``). A save state under a name of
    the player's own is none."""
    found: dict = {}
    for e in _dirs(folder):
        name = e.name.partition(".")[0]
        if _NAME.fullmatch(name):
            try:
                at = e.stat()
            except OSError:
                continue
            found.setdefault(name, []).append((at.st_mtime, at.st_size, e.path))
    return tuple(sorted((Kept(name, max(f[0] for f in files), sum(f[1] for f in files),
                              tuple(f[2] for f in files)) for name, files in found.items()),
                        key=lambda c: -c.used))


def shared(folder: str) -> tuple:
    """The files of rows the folder's checkpoints share, the one used last first (``Kept``)."""
    found = []
    for e in _dirs(folder):
        if _ROWS.fullmatch(e.name):
            try:
                found.append(Kept(e.name, e.stat().st_mtime, e.stat().st_size, (e.path,)))
            except OSError:
                pass
    return tuple(sorted(found, key=lambda c: -c.used))


def _remove(paths) -> int:
    """Remove files, in order, up to one that is held. Returns the bytes that went."""
    gone = 0
    for path in paths:
        try:
            size = os.path.getsize(path)
            os.remove(path)
        except FileNotFoundError:
            continue
        except OSError:
            break
        gone += size
    return gone


def clear(folder: str, before: float, spare=frozenset()) -> tuple:
    """Remove the checkpoints last used before ``before`` (seconds since 1970), each with its
    save state, and the rows only they shared; not the ones named in ``spare``. Returns (how
    many, the bytes freed)."""
    n = gone = 0
    for c in kept(folder):
        if c.used < before and c.name not in spare:
            size = _remove(c.files)
            n, gone = n + bool(size), gone + size
    # each is as young as the youngest checkpoint that names it
    return n, gone + sum(_remove(c.files) for c in shared(folder) if c.used < before)


def clear_old(folder: str, start: str) -> tuple:
    """What a play clears as it starts from save state ``start``: the checkpoints a ``lifetime``
    older than the one last used before now, so that the first play after days without one still
    has them all. Returns as ``clear`` does."""
    life, have = lifetime(), kept(folder)
    used(folder, start)
    if not life or not have:
        return 0, 0
    before = have[0].used - life
    have = kept(folder)
    return clear(folder, before, {c.name for c in have if c.used < before and _alone(c)})


def _alone(c: Kept) -> bool:
    """Whether a checkpoint holds its rows itself, as they were written before K38: those go by
    the player's word only (``fk sim checkpoints --clear``)."""
    try:
        return not _rows_files(c.files[0])
    except (OSError, ValueError):
        return True


# TEST: K8 an edit to a statement that had not started keeps the checkpoint; one that had drops it
# TEST: K8 the rows are written once: a checkpoint's file does not grow with the record, one of a
#       resumed play names the rows it went on from, and one in the form before is still read
# TEST: K38 a checkpoint not used for the lifetime goes with its save state and its rows; one that
#       was loaded, one a living checkpoint's rows go on from, and a save under another name stay

"""Saving and resuming a play (K8).

A play from a ``from`` line saves checkpoints. A checkpoint's key is the ``from`` line and every
statement started by then: its place in the blocks, its words, and the content of the files it
read if it had acted. A rerun resumes from the newest checkpoint whose key the plan still gives,
at a tick not past its end; an edit to what had not started keeps it.

A checkpoint is a save state of the planner game named ``play-<12 hex of its key>`` and, beside
it in ``<folder>/checkpoints/``, ``<name>.json``: its key, tick, the play's start tick, the
statements' states and the record so far.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass

from ..compile import content
from .plan import pastes_entity

__all__ = ["Checkpoint", "key_at", "save", "resume_point", "PREFIX"]

PREFIX = "play-"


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


def _key(plan, entries, base_dir):
    """``entries``: (place, started, acted) for every statement of the play."""
    parts = [f"from {plan.start or ''}"]
    for place, started, acted in sorted(entries, key=lambda e: e[0]):
        if not started:
            continue
        item, kinds = item_at(plan, place)
        if item is None:
            parts.append(f"{place}:gone")
            continue
        parts.append(f"{place}:{'/'.join(kinds)}:{getattr(item, 'text', '')}")
        if acted:
            parts.extend(_file_key(p) for p in _files(item, base_dir))
    return content.key(tuple(parts))


def key_at(plan, states, *, base_dir: str = ".") -> str:
    """The checkpoint key of a play's state: ``states`` are the play's statements
    (``Play.states()``)."""
    return _key(plan, [(tuple(s.place), s.started is not None, s.done is not None)
                       for s in states if s.kind not in ("seq", "par")], base_dir)


def save(game, plan, states, tick: int, folder: str, *, snapshot=None, record=None,
         start_tick: int = 0, base_dir: str = ".") -> str:
    """Save a checkpoint: a save state of the planner game under its key, and its data beside
    it. Returns the save state's name."""
    from . import record as rec
    key = key_at(plan, states, base_dir=base_dir)
    name = PREFIX + key[:12]
    game.save(name)
    os.makedirs(_dir(folder), exist_ok=True)
    data = {"key": key, "tick": int(tick), "start": int(start_tick), "save": name,
            "snapshot": snapshot or [],
            "record": rec.to_rows(record) if record is not None else []}
    tmp = os.path.join(_dir(folder), name + ".json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f)
    os.replace(tmp, os.path.join(_dir(folder), name + ".json"))
    return name


def resume_point(plan, folder: str, *, base_dir: str = "."):
    """The newest checkpoint whose key the plan still gives, at a tick not past its end, or
    None."""
    from . import record as rec
    d = _dir(folder)
    if not os.path.isdir(d):
        return None
    best = None
    for f in sorted(os.listdir(d)):
        if not (f.startswith(PREFIX) and f.endswith(".json")):
            continue
        try:
            with open(os.path.join(d, f), encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            continue
        entries = [(tuple(e["place"]), e.get("started") is not None, e.get("done") is not None)
                   for e in data.get("snapshot", ())]
        if _key(plan, entries, base_dir) != data.get("key"):
            continue
        start = int(data.get("start", 0))
        if plan.end is not None:
            end = start + plan.end[1] if plan.end[0] == "at+" else plan.end[1]
            if int(data["tick"]) > end:
                continue
        if best is None or int(data["tick"]) > best.tick:
            best = Checkpoint(data["save"], data["key"], int(data["tick"]), start,
                              data["snapshot"], rec.from_rows(data.get("record", ())))
    return best


# TEST: K8 an edit to a statement that had not started keeps the checkpoint; one that had drops it

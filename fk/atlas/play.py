"""A play's record as columns over time (K18, K19, K37)."""
from __future__ import annotations

import gzip
import json
import os

from .tables import num

__all__ = ["Play", "Earlier", "words_of"]

_TABLES = ("made", "used", "stands", "ghosts", "stock")


def words_of(words: str) -> dict:
    """What a paste's words say: ``file``, ``place`` (x, y, rot) and ``surface``."""
    w = str(words).split()
    out = {"file": None, "place": (0, 0, 0), "surface": None}
    if len(w) > 1 and w[1].endswith(".fkp"):
        out["file"] = w[1].strip("\"'")
    for n, t in enumerate(w):
        if t.startswith("@"):
            try:
                at = [int(v) for v in t[1:].split(",")]
                out["place"] = (*at, 0, 0, 0)[:3] if len(at) > 1 else (0, 0, 0)
            except ValueError:
                pass
        elif t == "on" and n + 1 < len(w):
            out["surface"] = w[n + 1]
    return out


class Play:
    """One play's record. ``more`` reads what was added to the file since the last call (a play
    that runs adds whole lines) and says whether there was any."""

    def __init__(self, path: str):
        self.path = path
        self._start()

    def _start(self):
        self._at, self._tail = 0, b""
        self.intervals, self.capital, self.actions, self.views = [], [], [], []
        self._nth = {}                  # an action's own number -> its place in ``actions``
        self.end = None

    def more(self) -> bool:
        if self.path.endswith(".gz"):
            if self._at:
                return False
            with gzip.open(self.path, "rb") as f:
                data = f.read()
            self._at = 1
        else:
            with open(self.path, "rb") as f:
                f.seek(max(0, self._at - len(self._tail)))
                if f.read(len(self._tail)) != self._tail:       # written anew: a play that ended
                    self._start()                               # (K37), or another of its name
                f.seek(self._at)
                data = f.read()
            data = data[:data.rfind(b"\n") + 1]                 # whole lines
            self._at += len(data)
            self._tail = (self._tail + data)[-400:]
        rows = [json.loads(line) for line in data.splitlines() if line.strip()]
        for r in rows:
            self._row(r)
        return bool(rows)

    def _row(self, r):
        kind = r.get("row")
        if kind == "interval":
            self.intervals.append(r)
        elif kind == "capital":
            by = {}
            for m in r.get("machines") or ():
                st = m.get("status")
                for name, n in (st.items() if isinstance(st, dict) else ((st or "", m.get("count", 0)),)):
                    by[name] = by.get(name, 0) + n
            self.capital.append({"tick": r["tick"], "by_status": by, "units": r.get("units")})
        elif kind == "action":
            n = r.get("n", len(self.actions))       # a row again: its paste was since built
            if n in self._nth:
                self.actions[self._nth[n]] = _action(r)
            else:
                self._nth[n] = len(self.actions)
                self.actions.append(_action(r))
        elif kind == "view":
            self.views.append({k: r.get(k) for k in ("line", "words", "tick", "lines")})
        elif kind == "end":
            self.end = r

    def research(self) -> tuple:
        """Every technology done by the last interval."""
        for r in reversed(self.intervals):
            got = r.get("research") or ()
            if len(got) > 2:
                return tuple(got[2])
        return ()

    def built(self) -> dict:
        """{(name of a paste, its tick): the tick its last ghost was up, or None}."""
        return {(a["by"], a["tick"]): a["built"] for a in self.actions if a["call"] == "paste"}

    def doc(self, plan: str | None) -> dict:
        iv = self.intervals

        def table(name) -> dict:
            keys = sorted({k for r in iv for k in r.get(name) or ()})
            cols = {k: [(r.get(name) or {}).get(k, 0) for r in iv] for k in keys}
            return {k: v for k, v in cols.items() if any(v)}
        done = {}
        for r in iv:
            for t in (r.get("research") or ("", 0, ()))[2]:
                done.setdefault(t, r["tick"])
        made, used, met = [], [], []
        for r in iv:
            grids = [g for g in (r.get("power") or {}).values() if g]
            made.append(round(sum(g.get("made") or 0 for g in grids)))
            used.append(round(sum(g.get("used") or 0 for g in grids)))
            met.append(num(min([1, *(g["met"] for g in grids
                                     if g.get("used") and g.get("met") is not None)])))
        kinds = sorted({k for r in iv for k in r.get("alerts") or ()})
        return {
            "tick": [r["tick"] for r in iv], **{k: table(k) for k in _TABLES},
            "robots": [r.get("robots") for r in iv], "logistic": [r.get("logistic") for r in iv],
            "research": [(r.get("research") or ["", 0])[:2] for r in iv], "done": done,
            "alerts": {k: [sum(((r.get("alerts") or {}).get(k) or {}).values()) for r in iv]
                       for k in kinds},
            "pollution": [num(r.get("pollution")) for r in iv],
            "evolution": [num(r.get("evolution"), 6) for r in iv],
            "power": {"made_j": made, "used_j": used, "worst_met": met},
            "capital": self.capital,
            "actions": [{k: v for k, v in a.items() if k not in ("cells", "gone", "tick")}
                        for a in self.actions],
            "views": self.views, "ended": (self.end or {}).get("tick"),
            "plan": plan.splitlines() if plan else []}


class Earlier:
    """The plays kept beside one: a game goes on from a save, so what stands was pasted in several
    of them. Each file is read once, for its pastes' names and ticks."""

    def __init__(self, play: str):
        self.play, self.read = os.path.abspath(play), {}

    @staticmethod
    def _pastes(path):
        with (gzip.open if path.endswith(".gz") else open)(path, "rb") as f:
            for line in f:
                if b'"action"' in line and (b'"pasted": [[' in line or b'"laid": [[' in line):
                    try:
                        r = json.loads(line)
                    except ValueError:              # a line half written
                        continue
                    if r.get("row") == "action" and isinstance(r.get("changed"), dict):
                        yield r

    def _files(self) -> list:
        """The other records of plays, the newest first, each with what its file is now."""
        out, folder = [], os.path.dirname(self.play)
        for n in os.listdir(folder):
            p = os.path.join(folder, n)
            if n.endswith((".jsonl", ".jsonl.gz")) and n not in ("record.jsonl", "writes.jsonl") \
                    and p != self.play:
                st = os.stat(p)
                out.append((st.st_mtime_ns, st.st_size, p))
        return sorted(out, reverse=True)

    def actions(self, wanted) -> list:
        """The pastes of ``wanted`` ({(name, tick)}), each from the newest play that has it."""
        wanted, out = set(wanted), []
        for *sig, p in self._files() if wanted else ():
            if not wanted:
                break
            had = self.read.get(p)
            if had is not None and had[0] == sig and wanted.isdisjoint(had[1]):
                continue
            has, mine = set(), []
            for r in self._pastes(p):
                key = (r["changed"].get("by"), r["changed"].get("tick", r.get("started")))
                has.add(key)
                if key in wanted:
                    mine.append(_action(r))
            self.read[p] = (sig, has)
            wanted -= has
            out += mine
        return out


def _action(r) -> dict:
    ch = r.get("changed") if isinstance(r.get("changed"), dict) else {}
    past = [p for p in ch.get("pasted") or ch.get("laid") or () if p and p[0]]
    xs, ys = [p[0][0] for p in past], [p[0][1] for p in past]
    said = words_of(r.get("words") or "")
    gone = [g for g in ch.get("removed") or () if g and g[0]]
    ordered = [g for g in ch.get("ordered") or () if g and g[0]]
    return {"line": r.get("line"), "name": r.get("name"), "words": r.get("words"),
            "call": ch.get("call"), "started": r.get("started"), "done": r.get("done"),
            "built": r.get("built"), "surface": said["surface"],
            "box": [min(xs), min(ys), max(xs), max(ys)] if xs else None, "pasted": len(past),
            "removed": len(gone), "ordered": len(ordered), "lines": ch.get("lines") or [],
            "by": ch.get("by"), "tick": ch.get("tick", r.get("started")), "cells": past,
            "gone": [*gone, *ordered]}

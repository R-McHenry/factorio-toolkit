"""The bundle's own forms: numbers, words by number, and files that are whole when a page reads
them (V10, V12)."""
from __future__ import annotations

import json
import math
import os
import time

from ..geom import cells as C

__all__ = ["Words", "num", "dumps", "Folder", "Place", "HERE"]


class Words:
    """Values to numbers in order of first use, as a column stores them; None is -1."""

    def __init__(self):
        self._at, self.rows = {}, []

    def __call__(self, value) -> int:
        if value is None:
            return -1
        key = value if isinstance(value, str) else json.dumps(value, sort_keys=True)
        got = self._at.get(key)
        if got is None:
            got = self._at[key] = len(self.rows)
            self.rows.append(value)
        return got


def num(v, places=4):
    """A figure as JSON holds it: None for one that is not known or has no limit."""
    if v is None or isinstance(v, bool):
        return v
    v = float(v)
    if not math.isfinite(v):
        return None
    r = round(v, places)
    return int(r) if r == int(r) and abs(r) < 1e15 else r


def dumps(doc) -> bytes:
    return json.dumps(doc, separators=(",", ":"), ensure_ascii=False, default=str).encode("utf-8")


class Folder:
    """A bundle's folder. ``put`` writes a file only when its text changed and keeps the names of
    the changed ones in ``changed``; a file is replaced whole, so a page that reads while fk
    writes sees the old one or the new one."""

    def __init__(self, path: str):
        self.path = os.path.abspath(path)
        self.changed, self.gone = [], []

    def full(self, rel: str) -> str:
        return os.path.join(self.path, *rel.split("/"))

    def put(self, rel: str, doc) -> str:
        return self.put_bytes(rel, dumps(doc))

    def put_bytes(self, rel: str, data: bytes) -> str:
        path = self.full(rel)
        try:
            if os.path.getsize(path) == len(data):
                with open(path, "rb") as f:
                    if f.read() == data:
                        return rel
        except OSError:
            pass
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = f"{path}.{os.getpid()}.tmp"
        with open(tmp, "wb") as f:
            f.write(data)
        for left in range(40, -1, -1):          # a page may hold the old one for a moment (Windows)
            try:
                os.replace(tmp, path)
                break
            except PermissionError:
                if not left:
                    raise
                time.sleep(0.05)
        if rel not in self.changed:
            self.changed.append(rel)
        if rel in self.gone:
            self.gone.remove(rel)
        return rel

    def drop(self, rel: str):
        """Take away a file the bundle no longer names."""
        try:
            os.remove(self.full(rel))
            self.gone.append(rel)
            if rel in self.changed:
                self.changed.remove(rel)
        except OSError:
            pass

    def took(self) -> tuple:
        """(changed, gone) since the last call."""
        got = self.changed, self.gone
        self.changed, self.gone = [], []
        return got


class Place:
    """Where a layout was pasted, ``x,y,rot`` (G17): its own cells to the map's."""

    def __init__(self, x=0, y=0, rot=0):
        self.x, self.y, self.rot = int(x), int(y), int(rot) % 4
        self.here = (self.x, self.y, self.rot) == (0, 0, 0)

    def cell(self, x, y) -> tuple:
        x, y = C.turn(x, y, self.rot)
        return x + self.x, y + self.y

    def box(self, b):
        return list(C.move_box(C.turn_box(tuple(b), self.rot), self.x, self.y))

    def area(self, b) -> list:
        """A box of edges, which may be halves: its corners turn about the middle of cell (0, 0)."""
        pts = []
        for x, y in ((b[0], b[1]), (b[2], b[3])):
            x, y = C.turn(x - 0.5, y - 0.5, self.rot)
            pts.append((x + 0.5 + self.x, y + 0.5 + self.y))
        out = [min(p[0] for p in pts), min(p[1] for p in pts),
               max(p[0] for p in pts), max(p[1] for p in pts)]
        return [int(v) if v == int(v) else v for v in out]

    def edge(self, e) -> list:
        (x, y), side = C.turn_edge(((e[0], e[1]), e[2]), self.rot)
        return [x + self.x, y + self.y, side]

    def d(self, d):
        return d if d is None or d < 0 else (d + self.rot * C.QUARTER) % C.DIR_STEPS

    def text(self) -> str:
        return f"{self.x},{self.y}" + (f",{self.rot}" if self.rot else "")


HERE = Place()

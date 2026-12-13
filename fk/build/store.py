"""Results saved and found again by the content of their inputs (U1-U3, U5, B17).

Reuse is invisible (U1): a result taken from a store is identical to the result of computing it
fresh now. A fresh build is one with empty stores and the same inputs; any difference between a
normal build and a fresh build is a bug. A result is saved when its step returns (B17), so a
script that stops or fails loses nothing. A step stopped by a wall-clock limit is reported
unfinished and is never saved as a result (U5).
"""
from __future__ import annotations

import os
import pickle

__all__ = ["Store", "MemoryStore"]


class Store:
    """A folder of results, one file for each key."""

    def __init__(self, root: str):
        self.root = root

    def _path(self, kind: str, key: str) -> str:
        return os.path.join(self.root, kind, key[:2], key + ".pkl")

    def get(self, kind: str, key: str):
        """The saved result, or None."""
        p = self._path(kind, key)
        if not os.path.exists(p):
            return None
        with open(p, "rb") as f:
            return pickle.load(f)

    def put(self, kind: str, key: str, value):
        """Save a result. Written to a temporary file and moved, so a stop mid-write leaves no
        half result."""
        p = self._path(kind, key)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = p + ".tmp"
        with open(tmp, "wb") as f:
            pickle.dump(value, f)
        os.replace(tmp, p)
        return value

    def clear(self):
        """Empty the store: the next build is a fresh build (U1)."""
        import shutil
        shutil.rmtree(self.root, ignore_errors=True)


class MemoryStore(Store):
    """A store that lives for one process."""

    def __init__(self):
        super().__init__("")
        self._d = {}

    def get(self, kind, key):
        return self._d.get((kind, key))

    def put(self, kind, key, value):
        self._d[(kind, key)] = value
        return value

    def clear(self):
        self._d.clear()

# TEST: U1 a normal build and a fresh build of every example write byte-equal layouts and reports
# TEST: U3 after a change, only the steps and units whose inputs changed run
# TEST: U5 a result stored after a wall-clock stop does not exist
# TEST: B17 killing a script after a step and running it again resumes from that step

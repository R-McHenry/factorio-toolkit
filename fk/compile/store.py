"""Results saved and found again by the content of their inputs (U1-U3, U5, B17).

Reuse is invisible (U1): a result taken from a store is identical to the result of computing it
fresh now. A fresh compile is one with empty stores and the same inputs; any difference between a
normal compile and a fresh compile is a bug. A result is saved when its step returns (B17), so a
script that stops or fails loses nothing. A step stopped by a wall-clock limit is reported
unfinished and is never saved as a result (U5).
"""
from __future__ import annotations

import os
import pickle

__all__ = ["Store", "MemoryStore", "nodes_of"]


def _walk(node, out):
    out.setdefault(node.path, node)
    for c in node.children.values():
        _walk(c, out)


def nodes_of(*values) -> dict:
    """The coordinate systems the values a step is called with stand in: {path: Node}, each
    root with every node below it. A design (its ``root``), a layout (its ``node``) or a result
    holding one (its ``layout``) names its system; a tuple, list or dict of them is read too."""
    from ..geom import Node
    out: dict = {}

    def look(v, depth=0):
        if isinstance(v, Node):
            _walk(v.root, out)
        elif isinstance(v, (tuple, list)) and depth < 2:
            for x in v:
                look(x, depth + 1)
        elif isinstance(v, dict) and depth < 2:
            for x in v.values():
                look(x, depth + 1)
        elif v is not None and not isinstance(v, (str, bytes, int, float, bool)):
            for name in ("root", "node", "layout"):
                x = getattr(v, name, None)
                if isinstance(x, Node):
                    _walk(x.root, out)
                elif name == "layout" and x is not None:
                    look(x, 2)
    for v in values:
        look(v)
    return out


class _Pickler(pickle.Pickler):
    def __init__(self, f, nodes):
        super().__init__(f)
        self.nodes = nodes

    def persistent_id(self, obj):
        from ..geom import Node
        if isinstance(obj, Node) and self.nodes.get(obj.path) is obj:
            return ("node", obj.path)
        return None


class _Unpickler(pickle.Unpickler):
    def __init__(self, f, nodes):
        super().__init__(f)
        self.nodes = nodes

    def persistent_load(self, pid):
        if pid[0] == "node" and pid[1] in self.nodes:
            return self.nodes[pid[1]]
        raise pickle.UnpicklingError(f"a saved result stands in {pid[1]!r}, which this call lacks")


class Store:
    """A folder of results, one file for each key."""

    def __init__(self, root: str):
        self.root = root

    def _path(self, kind: str, key: str) -> str:
        return os.path.join(self.root, kind, key[:2], key + ".pkl")

    def get(self, kind: str, key: str, nodes=None):
        """The saved result, or None. A coordinate system the result shares with the caller's
        values (``nodes``, ``nodes_of``) comes back as the caller's own node, so its pieces can
        be read and merged with theirs."""
        p = self._path(kind, key)
        if not os.path.exists(p):
            return None
        with open(p, "rb") as f:
            return _Unpickler(f, nodes or {}).load()

    def put(self, kind: str, key: str, value, nodes=None):
        """Save a result. A node of the caller's (``nodes``) is saved as a name, not a copy.
        Written to a temporary file and moved, so a stop mid-write leaves no half result."""
        p = self._path(kind, key)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = p + ".tmp"
        with open(tmp, "wb") as f:
            _Pickler(f, nodes or {}).dump(value)
        os.replace(tmp, p)
        return value

    def clear(self):
        """Empty the store: the next compile is a fresh compile (U1)."""
        import shutil
        shutil.rmtree(self.root, ignore_errors=True)


class MemoryStore(Store):
    """A store that lives for one process."""

    def __init__(self):
        super().__init__("")
        self._d = {}

    def get(self, kind, key, nodes=None):
        return self._d.get((kind, key))

    def put(self, kind, key, value, nodes=None):
        self._d[(kind, key)] = value
        return value

    def clear(self):
        self._d.clear()

# TEST: U1 a normal compile and a fresh compile of every example write byte-equal layouts and reports
# TEST: U3 after a change, only the steps and units whose inputs changed run
# TEST: U5 a result stored after a wall-clock stop does not exist
# TEST: B17 killing a script after a step and running it again resumes from that step

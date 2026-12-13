"""fkcore.lanenative: the glue between ``fkcore.lanesearch`` and its Rust port in fkroute
(``fkroute.NativeTree``, the lane search's data model and LaneTree's methods; milestone M1 of
the whole-module port).

The kernel states no lane rule: it reads ``lanephys.table()`` (taken by ``steiner`` at import)
and the entry table built here from ``lanephys.entry`` (``entry_rows``). ``ready()`` hands both
over once and says whether the kernel has the port; ``tree(t)`` converts a ``LaneTree``;
``roundtrip(kind, obj)`` converts an object into the kernel's model and back (a check that the
model holds every field). Stdlib only, apart from fkroute itself.
"""
from __future__ import annotations

import itertools

from fk.physics import lanephys as phys
from . import steiner

__all__ = ["entry_rows", "ready", "tree", "roundtrip", "same"]

_READY = [None]


def entry_rows():
    """``lanephys.entry`` for every carrier, heading, feed heading and count (0, 1, 2) of feeds
    per heading: (carrier, heading 0-3, feed heading 0-3, [counts], via or None)."""
    rows = []
    for carrier in phys.CARRIERS:
        for d in range(4):
            for src in range(4):
                for counts in itertools.product(range(3), repeat=4):
                    feeds = [(h * 4,) for h in range(4) for _ in range(counts[h])]
                    rows.append((carrier, d, src, list(counts),
                                 phys.entry(carrier, d * 4, src * 4, feeds)))
    return rows


def _kernel():
    return steiner._native if steiner._native is not None else steiner._found


def ready():
    """The kernel, with both tables taken, where it has the lane search's port; else None."""
    if _READY[0] is not None:
        return _READY[0] or None
    n = _kernel()
    if n is None or not hasattr(n, "NativeTree"):
        _READY[0] = False
        return None
    if not n.physics_ready():
        n.physics(phys.table())
    n.physics_entry(entry_rows())
    _READY[0] = n
    return n


def tree(t):
    """The kernel's copy of LaneTree ``t``."""
    return ready().NativeTree.from_py(t)


def roundtrip(kind, obj):
    """``obj`` (kind: tree, goal, put, host, hosts, host_map, standing, job, plan) into the
    kernel's model and back."""
    return ready().ls_roundtrip(kind, obj)


_PLAIN = (type(None), bool, int, float, str)


def _attrs(o):
    """An object's attributes, by name (the order they were set in is no part of its value)."""
    return dict(sorted(vars(o).items()))


def same(a, b, path="", seen=None):
    """Where ``a`` and ``b`` differ, as a path ("" where they are the same): values compared as
    Python compares them, dicts in their order too, objects of fkcore's classes field by field
    (their ``__dict__``), a dict subclass's or a list subclass's own attributes as well."""
    if seen is None:
        seen = set()
    if type(a) is not type(b):
        if not (isinstance(a, (set, frozenset)) and isinstance(b, (set, frozenset))):
            return f"{path}: type {type(a).__name__} != {type(b).__name__}"
    if isinstance(a, _PLAIN):
        if a != b or (isinstance(a, float) and repr(a) != repr(b)):
            return f"{path}: {a!r} != {b!r}"
        return ""
    if id(a) in seen:
        return ""
    if isinstance(a, dict):
        if list(a.keys()) != list(b.keys()):
            return f"{path}: keys {list(a)[:6]}... != {list(b)[:6]}... (or their order)"
        for k in a:
            got = same(a[k], b[k], f"{path}[{k!r}]", seen)
            if got:
                return got
        if hasattr(a, "__dict__") and type(a) is not dict:
            return same(_attrs(a), _attrs(b), path + ".__dict__", seen)
        return ""
    if isinstance(a, (list, tuple)):
        if len(a) != len(b):
            return f"{path}: len {len(a)} != {len(b)}"
        for i, (x, y) in enumerate(zip(a, b)):
            got = same(x, y, f"{path}[{i}]", seen)
            if got:
                return got
        if hasattr(a, "__dict__") and type(a) not in (list, tuple):
            return same(_attrs(a), _attrs(b), path + ".__dict__", seen)
        return ""
    if isinstance(a, (set, frozenset)):
        return "" if a == b else f"{path}: sets differ: {sorted(map(repr, a ^ b))[:6]}"
    if type(a).__module__.startswith("fk.router.carried.") and hasattr(a, "__dict__") \
            and not type(a).__module__.endswith("handopts"):
        seen.add(id(a))
        if a is b:
            return ""
        return same(_attrs(a), _attrs(b), path, seen)
    return "" if a == b else f"{path}: {a!r} != {b!r}"

"""The content key of step data (U2, U4, M30).

A step's result depends only on the data passed into it, and stores key on the content of that
data. ``key`` gives a stable hash of any step data: dataclasses (fields marked
``metadata={"key": False}`` are left out, so ``data { }`` changes no key, M30), mappings (by
sorted key), sequences, sets (sorted), numbers, text, and geometric values (read in their own
node: a value's key does not depend on where its node stands in a parent). No key holds a
clock, a path outside the inputs, or an object's identity (U4).
"""
from __future__ import annotations

import dataclasses
import hashlib

__all__ = ["key", "canon", "file_key", "code_key"]


def canon(v):
    """Step data -> a canonical nest of tuples, text and numbers."""
    from ..geom import transform as T
    if v is None or isinstance(v, (bool, int, str)):
        return v
    if isinstance(v, float):
        return ("f", repr(v))
    if isinstance(v, bytes):
        return ("b", hashlib.sha256(v).hexdigest())
    if isinstance(v, T.Node):
        return ("node", v.path)
    if isinstance(v, T._Value):
        return (type(v).__name__, canon(v._key()))
    if isinstance(v, T.Transform):
        return ("t", v.x, v.y, v.rot)
    if dataclasses.is_dataclass(v) and not isinstance(v, type):
        return (type(v).__name__,) + tuple(
            (f.name, canon(getattr(v, f.name))) for f in dataclasses.fields(v)
            if f.metadata.get("key", True))
    if isinstance(v, dict) or hasattr(v, "items"):
        return ("map",) + tuple(sorted((canon(k), canon(x)) for k, x in v.items()))
    if isinstance(v, (set, frozenset)):
        return ("set",) + tuple(sorted(map(canon, v), key=repr))
    if isinstance(v, (list, tuple)):
        return tuple([x if type(x) is str else canon(x) for x in v])
    if callable(v):
        return ("fn", getattr(v, "__module__", ""), getattr(v, "__qualname__", repr(type(v))),
                code_key(v))
    raise TypeError(f"{type(v).__name__} is not step data: a step takes values (B19)")


def key(*values) -> str:
    """The content key of some step data."""
    return hashlib.sha256(repr(canon(values)).encode()).hexdigest()


def file_key(path: str) -> str:
    """The content key of a file."""
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def code_key(fn=None) -> str:
    """The key of the code a result came from: the toolkit's version and, for a script's own
    function (a policy, a check, a patch), its source text. A result saved by other code is not
    found again (U1)."""
    import inspect
    from .. import __version__
    if fn is None:
        return __version__
    try:
        return hashlib.sha256(inspect.getsource(fn).encode()).hexdigest()[:16]
    except (OSError, TypeError):
        return __version__

# TEST: U2 equal data gives equal keys in two processes; unequal data gives unequal keys
# TEST: U4 no step reads a clock: a compile run twice gives byte-equal results
# TEST: M30 a change to data alone leaves every key as it was

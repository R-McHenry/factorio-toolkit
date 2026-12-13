# carried: stand-in for prototype/fkcore/avail.py (pure choices from passed-in values)
"""What the factory can build now, as a plain value the caller passes in.

The prototype read this from a game (a stock snapshot, ``out/avail.json``). Here nothing is read:
the process holds one :class:`Snapshot` whose ``sup`` is either None (nothing known: every rung
of a family is taken to be buildable) or a set of prototype names the force can build now.
:func:`using` / :func:`install` set it from a value passed in (``calls.route(..., buildable=...)``
does it for the length of a call). No file, no game, no environment is read.

The call sites of the router keep their prototype form: ``snapshot().sup is None``,
``buildable(name)``, ``HANDS``, ``is_any(word)``, ``choose(family, name, need)``.
"""
from __future__ import annotations

import contextlib
from dataclasses import dataclass, field

__all__ = ["HANDS", "POLES", "FAMILIES", "LIBRARY", "ANY", "BEST", "Snapshot", "AvailError",
           "is_any", "is_best", "buildable", "locked", "choose", "drain", "install", "snapshot",
           "using", "set_unread", "unread", "state", "restore"]

#: short hands, LOWEST first: ``any`` is the cheapest the force can build, and the hands step
#: raises a connector whose flow needs a faster one. ``best`` asks for the other end.
HANDS = ("inserter", "fast-inserter")
#: coverage poles, best first
POLES = ("medium-electric-pole", "small-electric-pole")
FAMILIES = {"hand": HANDS, "pole": POLES}
#: what ``any`` takes when nothing was passed in and no ``unread`` pick was made
LIBRARY = {"hand": "fast-inserter", "pole": "medium-electric-pole"}
#: the words that ask for a family, and the one that takes the family's other end
ANY = frozenset({"any", "auto", "whatever", "best"})
BEST = frozenset({"best"})


class AvailError(ValueError):
    """``any`` with nothing to choose by."""


def is_any(word):
    """True for the words that ask for a family instead of a prototype (``any``, ``auto``)."""
    return isinstance(word, str) and word.strip().lower() in ANY


def is_best(word):
    """True for ``best``: the family's other end (a fast inserter)."""
    return isinstance(word, str) and word.strip().lower() in BEST


@dataclass
class Snapshot:
    """What the force can build now: ``sup`` a set of prototype names, or None (not known)."""
    sup: object = None
    tick: int = 0
    when: str = ""

    def known(self, name):
        return self.sup is not None and name in self.sup

    def buildable(self, name, need=1):
        """True when ``name`` is in the set passed in (None: False, as with nothing read)."""
        return self.known(name)

    def locked(self, name):
        return False


_snapshot = Snapshot()
_notes = []
#: {family: prototype} that ``any`` takes when no set was passed in
_unread = {}


def snapshot():
    """The snapshot this process uses (``sup`` None when nothing was passed in)."""
    return _snapshot


def install(buildable_names=None):
    """Use ``buildable_names`` (an iterable of prototype names, or None) as this process's
    snapshot. -> the snapshot."""
    global _snapshot
    _snapshot = Snapshot(None if buildable_names is None else frozenset(buildable_names))
    return _snapshot


def state():
    """What a call changes in this process, for :func:`restore`."""
    return _snapshot, dict(_unread)


def restore(saved):
    """Put back what :func:`state` returned."""
    global _snapshot, _unread
    _snapshot, _unread = saved[0], dict(saved[1])


def set_unread(picks):
    """{family: prototype} that ``any`` takes while no set was passed in. -> all of them."""
    for fam in picks:
        if fam not in FAMILIES:
            raise AvailError(f"unread: no family {fam!r} ({', '.join(sorted(FAMILIES))})")
    _unread.update(picks)
    return dict(_unread)


def unread():
    return dict(_unread)


def buildable(name, need=1):
    """True when ``name`` is in the passed-in set (nothing passed in: False)."""
    return _snapshot.buildable(name, need)


def locked(name):
    """Always False: a passed-in set has no research state."""
    return False


@contextlib.contextmanager
def using(buildable_names, unread_picks=None):
    """``buildable_names`` (an iterable of names, a :class:`Snapshot`, or None to leave the
    snapshot as it is) as this process's snapshot inside the ``with``; ``unread_picks``
    ({family: prototype}) as the ``any`` fallback; both put back after."""
    saved = state()
    try:
        if isinstance(buildable_names, Snapshot):
            globals()["_snapshot"] = buildable_names
        elif buildable_names is not None:
            install(buildable_names)
        if unread_picks:
            set_unread(unread_picks)
        yield _snapshot
    finally:
        restore(saved)


def choose(family, name=None, need=1):
    """(prototype, note) for ``name``: as given when it names one, else the family's choice.

    ``any`` walks the family's list (a hand's lowest rung first, a pole's best first; ``best``
    the other way) and takes the first the passed-in set holds; with no set passed in, the
    ``unread`` pick of the family, else ``LIBRARY``. The note is None for a name given, else one
    report line."""
    if family not in FAMILIES:
        raise ValueError(f"avail: family is one of {', '.join(sorted(FAMILIES))}, got {family!r}")
    if not is_any(name):
        return name, None
    names = list(FAMILIES[family])
    want = "best" if is_best(name) else "any"
    if is_best(name):
        names.reverse()
    snap = _snapshot
    if snap.sup is not None:
        for got in names:
            if snap.known(got):
                return got, _say(f"{family}={want}: {got} (buildable by the set passed in)")
    if family in _unread:
        got = _unread[family]
        return got, _say(f"{family}={want}: {got} (nothing buildable passed in: the unread pick)")
    got = LIBRARY[family]
    return got, _say(f"{family}={want}: {got} (nothing buildable passed in)")


def _say(line):
    if line not in _notes:
        _notes.append(line)
    return line


def drain():
    """The notes of the choices made since the last drain, each once."""
    global _notes
    out, _notes = _notes, []
    return out

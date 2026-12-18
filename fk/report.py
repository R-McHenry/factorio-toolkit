"""Findings and step results: what every step hands back beside its data (B16, R2, J6).

A design problem is a :class:`Finding`, a row of data. Nothing in the toolkit raises for one
(B16, J2, J6): a call raises only :class:`Misuse` (the call was used wrongly) or
:class:`Broken` (an invariant of the toolkit broke). A make script's own findings are the same
rows (B10) and reach the same report and verdict.
"""
from __future__ import annotations

from dataclasses import dataclass, field

__all__ = ["Finding", "Misuse", "Broken", "Result", "Frozen", "DESIGN_BOUND", "LIMITED", "UNRESOLVED"]

#: the three classes of a shortfall (J3)
DESIGN_BOUND = "design-bound"
LIMITED = "limited-by-setting"
UNRESOLVED = "unresolved"


class Misuse(ValueError):
    """A call used wrongly: an option it does not have, a path that names nothing (B16).

    ``advice`` is the line to write instead, where there is one; it is kept on the exception and
    shown after the message."""

    def __init__(self, msg: str = "", *args, advice: str = ""):
        super().__init__(msg, *args)
        self.advice = advice

    def __str__(self) -> str:
        base = super().__str__()
        return f"{base} ({self.advice})" if self.advice else base


class Broken(RuntimeError):
    """An invariant of the toolkit broke (B16, J6, I1). The only thing beside unreadable source
    that stops a compile by itself."""


@dataclass(frozen=True)
class Finding:
    """One thing a step found, as data.

    ``code`` is a short stable word a script can test (``unrouted``, ``leak``, ``short``,
    ``patch-miss``, ``unserved``, ``no-rate`` ...). ``where`` names the thing: an instance path,
    a net, a port path, or a cell written ``x,y``. ``cls`` is a shortfall's class (J3), empty
    otherwise. ``advice`` is the line to write instead, where there is one (M4, A9, K5).
    """
    code: str
    where: str
    msg: str
    line: int | None = None
    file: str = ""
    step: str = ""
    cls: str = ""
    advice: str = ""
    warning: bool = False

    def text(self) -> str:
        head = f"{self.file}:{self.line}: " if self.line else ""
        tail = f" ({self.advice})" if self.advice else ""
        return f"{head}{self.code} {self.where}: {self.msg}{tail}"


@dataclass(frozen=True)
class Result:
    """What every step result carries beside its own fields (B8, B16, U6).

    ``findings`` are the step's findings; ``lines`` its report as text, which nothing reads
    back. A step result is a value (B13, B19): frozen, compared and hashed by content.
    """
    findings: tuple = field(default=(), kw_only=True)
    lines: tuple = field(default=(), kw_only=True)


class Frozen(dict):
    """A mapping that cannot be changed (B19) and can be stored (B17): what step data holds
    where it holds a table by name."""
    __slots__ = ()

    def _no(self, *a, **k):
        raise TypeError("step data is not changed in place (B19): build a new one")
    __setitem__ = __delitem__ = clear = pop = popitem = setdefault = update = _no

    def __hash__(self):
        return hash(tuple(sorted(repr(i) for i in self.items())))

    def __reduce__(self):
        return (Frozen, (dict(self),))

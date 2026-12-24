"""The force a compile is for: its research, stated by the make script and never assumed (F2, C5).

A compile states its force once, with :func:`force`::

    force(research="none")                      # no research: inserter hand 1, bulk hand 1
    force(research="all")                       # every technology: 4, 12
    force(research=["inserter-capacity-bonus-2", "transport-belt-capacity-2"])

Named technologies count with their prerequisites, as the oracle researches them. What the force
gives (the inserter hand, the bulk inserter hand, the belt stack) is read from the game's
technologies (``fk/facts/data/research.json``). The judge (``judge.lanes.build``,
``facts.rates.inserter_rate``), the router (the carried router's hand size) and the oracle
(``measure``, ``lua_mode``) read this one statement. A step that needs the hand size when no
force was stated stops with :class:`NoForce`, which lists the options: the same pattern as a
burner with no fuel (A2). The design does not state a force: it is the make script's.

Under ``fk compile`` the statement is kept in the run context, and it is part of every step's
content key (U2): a result saved under one force is not reused under another. A script run with
no run context keeps it for the process.
"""
from __future__ import annotations

import contextvars
import json
import os
from dataclasses import dataclass
from functools import lru_cache

from .report import Misuse

__all__ = ["Force", "NoForce", "force", "stated", "hands", "research_of", "force_of",
           "that_count", "OPTIONS", "clear"]

#: what a compile may state
OPTIONS = ('research="none"', 'research="all"', 'research=["TECHNOLOGY", ...]')

_bare: contextvars.ContextVar = contextvars.ContextVar("fk_force", default=None)


class NoForce(Misuse):
    """A step needs the force's hand size and the compile stated no force."""


@dataclass(frozen=True)
class Force:
    """A stated force: its research as written, and what that gives."""
    research: object                # "none" | "all" | (technology, ...)
    hand: int = 1                   # 1 + inserter_stack_size_bonus
    bulk_hand: int = 1              # 1 + bulk_inserter_capacity_bonus
    belt_stack: int = 1             # 1 + belt_stack_size_bonus

    @property
    def hands(self) -> tuple:
        return (self.hand, self.bulk_hand)

    def text(self) -> str:
        r = self.research if isinstance(self.research, str) else ",".join(self.research)
        return (f"force: research {r}; inserter hand {self.hand}, bulk hand {self.bulk_hand}, "
                f"belt stack {self.belt_stack}")


@lru_cache(maxsize=1)
def _techs() -> dict:
    from .facts import pack
    path = pack.path("research.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)["technologies"]


def research_of(research):
    """A research as written -> its canonical form: "none", "all" or a sorted tuple of names.
    ``"a,b"`` names two technologies. Raises :class:`NoForce` for None and Misuse for a name
    that is no technology."""
    if research is None:
        raise NoForce("no force is stated: the compile states its research",
                      advice="force(" + " | ".join(OPTIONS) + ")")
    if isinstance(research, str):
        if research in ("none", "all"):
            return research
        research = [t for t in research.split(",") if t.strip()]
    names = tuple(sorted({str(t).strip() for t in research}))
    if not names:
        return "none"
    techs = _techs()
    bad = [t for t in names if t not in techs]
    if bad:
        raise Misuse(f"research: no technology {', '.join(bad)}",
                     advice="force(" + " | ".join(OPTIONS) + ")")
    return names


def force_of(research) -> Force:
    """The force a research gives, without stating it."""
    r = research_of(research)
    techs = _techs()
    if r == "none":
        done = set()
    elif r == "all":
        done = set(techs)
    else:
        done, todo = set(), list(r)
        while todo:                     # each named technology with its prerequisites
            t = todo.pop()
            if t not in done:
                done.add(t)
                todo.extend(techs[t].get("prerequisites") or ())
    bonus = {"inserter-stack-size-bonus": 0, "bulk-inserter-capacity-bonus": 0,
             "belt-stack-size-bonus": 0}
    for t in done:
        for k, v in (techs[t].get("effects") or {}).items():
            bonus[k] = bonus.get(k, 0) + v
    return Force(r, 1 + bonus["inserter-stack-size-bonus"],
                 1 + bonus["bulk-inserter-capacity-bonus"], 1 + bonus["belt-stack-size-bonus"])
    # TEST: F2 research none gives hands (1, 1), all (4, 12) with belt stack 4, a named
    #       technology counts its prerequisites; an unknown name is refused


def that_count(technologies) -> object:
    """Of the technologies a force has, those that change what a force gives here (a hand, the belt
    stack), as a research to state: a long list of researched technologies in its short form."""
    techs = _techs()
    gives = {"inserter-stack-size-bonus", "bulk-inserter-capacity-bonus", "belt-stack-size-bonus"}
    got = {t for t in technologies if gives & set((techs.get(t) or {}).get("effects") or ())}
    return research_of(got) if got else "none"


def force(research=None) -> Force:
    """State the compile's force (F2, C5): ``research`` is ``"none"``, ``"all"`` or technology
    names. Kept in the run context under ``fk compile``; for the process otherwise."""
    f = force_of(research)
    from .compile import context
    run = context.current()
    if run is not None:
        run.force = f
    else:
        _bare.set(f)
    return f


def stated() -> Force | None:
    """The force the compile stated, or None."""
    from .compile import context
    run = context.current()
    if run is not None:
        return getattr(run, "force", None)
    return _bare.get()


def clear():
    """Forget a force stated outside a run context (tests)."""
    _bare.set(None)


def hands() -> tuple:
    """(hand, bulk hand) of the stated force. With none stated: :class:`NoForce`, listing the
    options."""
    f = stated()
    if f is None:
        raise NoForce("the inserters' hand size depends on the force's research, and no force is "
                      "stated: state one of none, all, or named technologies",
                      advice="force(" + " | ".join(OPTIONS) + ")   or   fk compile --research "
                      "none|all|NAME,NAME")
    return f.hands
    # TEST: F2 C5 with no force stated the judge, the router and the oracle stop with NoForce,
    #       which lists none, all and named technologies

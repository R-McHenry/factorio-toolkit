"""The plan file (K1-K5, K14-K16, K21).

    file    := item*                               # the file is one ( ) block (K2)
    item    := block | action | trigger | wait | end | from
    block   := '[' item* ']'                       # each item starts once the one before is done
             | '(' item* ')'                       # the items start together; done once all are
    action  := [NAME ':'] WORD args                # paste place remove decon game save speed stop
                                                   # warn, and a view (K21): read walk compare
    trigger := 'on' NAME ['repeat' TIME] 'when' COND 'do' item
    wait    := 'when' COND | 'at' TIME | 'at' '+' TIME
    end     := 'end' TIME | 'end' '+' TIME         # K6
    from    := 'from' SAVE                         # K8

Every statement starts when the play does; no statement waits on the line above it, and the
only order is what blocks write (K1). A comma that ends a word separates statements as a newline
does; a ``(`` inside a condition belongs to the condition (K2). A plan has no stages: it is
actions and the conditions they wait on (K14). A wait that nothing waits on is refused before
anything runs, naming the line and what to write instead (K5).
"""
from __future__ import annotations

from dataclasses import dataclass

__all__ = ["PlanError", "Block", "Action", "Trigger", "Wait", "Plan", "parse", "check",
           "ACTION_WORDS", "VIEW_WORDS", "ticks_of"]

ACTION_WORDS = ("paste", "place", "remove", "decon", "game", "save", "speed", "stop", "warn")  # K3
VIEW_WORDS = ("read", "walk", "compare")                                                        # K21


class PlanError(ValueError):
    """A plan that is refused before anything runs: carries the line and what to write."""

    def __init__(self, line, msg, advice=""):
        super().__init__(f"line {line}: {msg}" + (f" (write: {advice})" if advice else ""))
        self.line, self.msg, self.advice = line, msg, advice


@dataclass(frozen=True)
class Block:
    kind: str                       # "seq" for [ ], "par" for ( )
    items: tuple
    line: int = 0


@dataclass(frozen=True)
class Action:
    word: str
    args: tuple                     # the words after it, as written
    name: str | None = None         # K16
    line: int = 0


@dataclass(frozen=True)
class Trigger:
    name: str
    cond: object                    # fk.planner.conditions.Cond
    do: object                      # an item
    repeat: int | None = None       # ticks
    line: int = 0


@dataclass(frozen=True)
class Wait:
    kind: str                       # "when" | "at" | "at+"
    cond: object = None
    ticks: int | None = None
    line: int = 0


@dataclass(frozen=True)
class Plan:
    body: Block                     # the file as one ( ) block
    end: tuple | None = None        # ("at" | "at+", ticks) (K6)
    start: str | None = None        # the `from` line's save (K8)
    text: str = ""


def ticks_of(text: str) -> int:
    """``8h``, ``90m``, ``10s``, ``1h30m`` -> game ticks (60 a second)."""
    import re
    total, pos = 0, 0
    for m in re.finditer(r"(\d+(?:\.\d+)?)([hms])", text):
        if m.start() != pos:
            break
        total += float(m.group(1)) * {"h": 216000, "m": 3600, "s": 60}[m.group(2)]
        pos = m.end()
    if pos != len(text) or not text:
        raise ValueError(f"a time is like 8h, 90m, 10s or 1h30m, got {text!r}")
    return int(total)


def parse(text: str) -> Plan:
    """Plan text -> ``Plan``. Calls :func:`check`."""
    # STUB: from the prototype's sim.plan_parse, for the grammar above
    # TEST: K2 [ ] and ( ) nest; an empty block is done at once; a comma separates statements
    raise NotImplementedError


def check(plan: Plan):
    """Refuse a wait that nothing waits on (K5): one not followed by an item in a ``[ ]`` block,
    directly or through the blocks between. Raises ``PlanError`` with the line and what to write
    instead."""
    # STUB
    # TEST: K5 a bare `when` at the top level is refused with the [ ] form to write
    raise NotImplementedError

# TEST: K1 two statements on following lines start together
# TEST: K14 a plan with no blocks is every action at once
# TEST: K15 paste and place take a layout a build wrote

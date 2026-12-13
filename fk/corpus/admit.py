"""Admission (C2, C4).

A design is admitted when its layout is built in the oracle's bare world, every consumer
measures within the oracle tolerance of the design's own figure in Lua mode, and every
intermittent connection carries its rate. Reach modes, balance included, are checked by the
judge's connection test and are not measured in the oracle.

A design that does not make an ask in Lua mode is short by design: its design or its ask is
corrected, with that measurement as the reason, before any route is graded against it (C4).
"""
from __future__ import annotations

from dataclasses import dataclass

from ..report import Result

__all__ = ["Admission", "admit", "short_by_design"]


@dataclass(frozen=True)
class Admission(Result):
    admitted: bool = False
    rows: tuple = ()                # ((port, own figure, measured, within), ...)


def short_by_design(design, table, own) -> tuple:
    """The asks the design does not make in Lua mode (C4): findings, each with the measurement."""
    # STUB: compare each consumer's ask with its Lua-mode figure (config.met)
    raise NotImplementedError


def admit(entry, design, layout, table) -> Admission:
    """Measure a routed layout for admission."""
    # STUB: oracle.lua_mode for the own figures; oracle.measure for the layout; config.within
    # with config.ORACLE; judge.reach for the reach modes
    # TEST: C2 each of the three conditions failing alone refuses admission
    raise NotImplementedError

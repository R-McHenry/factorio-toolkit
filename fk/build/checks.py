"""Each check is a call; the script chooses which run (B10, Q11, I1, Y7, M22).

A check takes step data and returns findings. ``CHECKS`` names the ones the toolkit ships; the
default build runs them all. A script's own check is any function that returns findings, or a
call of ``fk.build.context.finding``.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..report import Result

__all__ = ["Checked", "CHECKS", "checks", "stop_on"]


@dataclass(frozen=True)
class Checked(Result):
    ran: tuple = ()                 # the names of the checks that ran


def _invariants(design, layout, catalog, **_):
    from ..layout.invariants import invariants
    return invariants(layout, catalog)


def _power(design, layout, catalog, **_):
    from ..covers.power import check_power
    from ..design.power import ids_of_layout, switches_of
    return check_power(layout, ids=ids_of_layout(design, layout), switches=switches_of(design),
                       catalog=catalog)


def _wires(design, layout, catalog, **_):
    from ..circuits.wires import checks as wire_checks
    return wire_checks(design.wires)


def _logistic(design, layout, catalog, **_):
    from ..covers.robots import check_robots
    return check_robots(layout, "logistic", catalog=catalog)


#: name -> check(design, layout, catalog) -> findings
CHECKS = {
    "invariants": _invariants,      # I1
    "power": _power,                # Q11
    "logistic": _logistic,          # Q11, Y12
    "wires": _wires,                # Y6, Y7
}


def checks(design, layout, *, run=None, catalog=None) -> Checked:
    """Run the named checks (default: every one of ``CHECKS``) and gather their findings."""
    names = tuple(CHECKS) if run is None else tuple(run)
    found = []
    for n in names:
        found.extend(CHECKS[n](design, layout, catalog))
    return Checked(ran=names, findings=tuple(found),
                   lines=tuple(f.text() for f in found))


def stop_on(result, *codes):
    """A script's own choice to stop on findings (J6): raises ``Stopped`` when ``result`` has a
    finding with one of ``codes``."""
    from .context import Stopped
    hit = [f for f in getattr(result, "findings", ()) if f.code in codes]
    if hit:
        raise Stopped("; ".join(f.text() for f in hit[:3]))
    return result

# TEST: B10 a script's own finding is in out/findings.txt and counted by the verdict

"""Each check is a call; the script chooses which run (B10, Q11, Q14, I1, Y7, M22).

A check takes step data and returns findings. ``CHECKS`` names the ones the toolkit ships; the
default compile runs them all. A script's own check is any function that returns findings, or a
call of ``fk.compile.context.finding``.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..report import Result

__all__ = ["Checked", "CHECKS", "checks", "stop_on", "ground_findings"]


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


def _power_budget(design, layout, catalog, **_):
    from ..covers.budget import check_power_budget
    from ..design.power import ids_of_layout, switches_of
    return check_power_budget(layout, ids=ids_of_layout(design, layout),
                              switches=switches_of(design), catalog=catalog)


def _wires(design, layout, catalog, **_):
    from ..circuits.wires import checks as wire_checks
    return wire_checks(design.wires)


def _logistic(design, layout, catalog, **_):
    from ..covers.robots import check_robots
    return check_robots(layout, "logistic", catalog=catalog)


def ground_findings(layout, ground, catalog=None) -> list:
    """Where the game would not let a piece of ``layout`` stand on ``ground`` (Z9): the ground a
    script hands over (a ``Terrain``, a planet's or a platform's), never one a step reads (Z4).
    Each is a finding, code ``ground``, naming the entity's key:

    - a surface condition the ground's properties fail (a chest on a platform, a thruster on a
      planet; ``fk.facts.platform``), judged only where the ground states properties;
    - a footprint cell on empty space (a platform's ``empty-space`` tile);
    - a thruster's or asteroid collector's edge rule broken: foundation under its rule's
      foundation cells, empty space on its empty cells; a thruster turned (it does not turn);
    - a footprint cell a cliff occupies (Z6: the toolkit holds this for every kind);
    - a mining drill with nothing to dig: no resource of a kind it digs under its mining area, or
      none of the ``resource`` it is set to mine (``dry-drill``); where that area leaves the box
      or meets ungenerated cells and none is seen, it is said as not known (``ground-unknown``).

    The layout stands in the ground's own cells.
    """
    from ..facts import platform as _platform
    from ..report import Finding
    if ground is None:
        return []
    if catalog is None:
        from ..facts.catalog import Catalog
        catalog = Catalog.load()
    empty = frozenset((getattr(ground, "blocked", None) or {}).get(_platform.EMPTY, ()))
    props = getattr(ground, "properties", None) or None
    cliffs = frozenset(getattr(ground, "cliffs", ()) or ())
    out = []
    for key in sorted(layout.entities):
        e = layout.entities[key]
        try:
            cells = set(layout.cells(catalog, e))
            cell, d = e.piece.xy(layout.node), e.piece.dir(layout.node)
        except (ValueError, KeyError, AttributeError):
            continue                    # the invariants check reports an entity it cannot place
        for code, msg in _platform.refusals(e.name, cell, d, cells, empty=empty, props=props):
            out.append(Finding("ground", key, f"{msg} ({code})", step="checks"))
        on = sorted(cells & cliffs)
        if on:
            out.append(Finding("ground", key, f"{e.name} stands on a cliff at {on[0][0]},{on[0][1]}"
                               f" (cliff)", step="checks"))
        dry = _dry_drill(layout, e, ground, catalog)
        if dry:
            out.append(Finding("ground", key, dry, step="checks"))
    out += _tunnels(layout, ground, catalog, _platform.EMPTY)
    return sorted(out, key=lambda f: f.where) if out else out
    # TEST: Z9 a layout with an iron-chest and a thruster on platform_ground gives a surface
    #       finding for the chest and none for a thruster with empty space behind it; the same
    #       layout with no ground gives no finding


#: the tiles no underground belt or pipe passes under: the game's data gives both kinds an
#: ``underground_collision_mask`` of lava and empty space (Space Age)
_NO_TUNNEL = ("lava", "lava-hot")


def _tunnels(layout, ground, catalog, empty) -> list:
    """A finding for each pair of underground ends whose tunnel passes under lava or empty space
    (Z9): the game leaves the two ends unjoined."""
    from ..report import Finding
    blocked = getattr(ground, "blocked", None) or {}
    under = {c: n for n in (*_NO_TUNNEL, empty) for c in blocked.get(n, ())}
    if not under:
        return []
    from ..judge import carriers
    g = carriers.graph(layout, catalog)
    out = []
    for a, b in sorted((*g.pairs.items(), *g.fluid_pairs.items())):
        if a > b:
            continue
        (ax, ay), (bx, by) = g.nodes[a].cell, g.nodes[b].cell
        between = [(x, y) for x in range(min(ax, bx), max(ax, bx) + 1)
                   for y in range(min(ay, by), max(ay, by) + 1) if (x, y) not in ((ax, ay), (bx, by))]
        hit = next((c for c in between if c in under), None)
        if hit is not None:
            out.append(Finding("ground", a, f"the tunnel from {ax},{ay} to {bx},{by} ({b}) passes "
                               f"under {under[hit]} at {hit[0]},{hit[1]}: the game does not join "
                               "its ends (tunnel)", step="checks",
                               advice="keep tunnels off those cells: Obstacles(no_underground=...)"))
    return out


def _dry_drill(layout, e, ground, catalog) -> str:
    """Why the mining drill ``e`` has nothing to dig on ``ground`` (Z9), or ""."""
    from ..covers import areas as A
    from ..facts import facts as _facts
    from ..facts import quality as _quality
    name = _quality.base(e.name)
    if A.kind_of(catalog, name) != "mining-drill":
        return ""
    radius = _facts.mining_radius(name)
    if radius is None:
        return ""
    try:
        x0, y0, x1, y1 = area = A.box2_cells(
            A.square2_at(A.entity_centre2(layout, e, catalog), radius))
    except (ValueError, KeyError, AttributeError):
        return ""                       # the invariants check reports an entity it cannot place
    cells = [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]
    here = sorted(res for res, at in ground.resources.items()
                  if _facts.mines(name, res) and any(c in at for c in cells))
    want = e.attr("resource")
    if want in here or (here and not want):
        return ""
    where = f"its mining area {x0},{y0}..{x1},{y1}"
    what = want or "resource it can dig"
    gx0, gy0, gx1, gy1 = ground.box
    if x0 < gx0 or y0 < gy0 or x1 > gx1 or y1 > gy1 or any(c in ground.ungenerated for c in cells):
        return (f"{name}: no {what} seen in {where}, and the ground handed over does not cover "
                f"all of it (ground-unknown)")
    if here:
        return f"{name}: no {want} in {where}, only {', '.join(here)} (dry-drill)"
    return (f"{name}: no {what} in {where}: it digs nothing, and the game refuses it at the "
            f"paste (dry-drill)")


def _ground(design, layout, catalog, ground=None, **_):
    return ground_findings(layout, ground, catalog)


#: name -> check(design, layout, catalog, ground=None) -> findings
CHECKS = {
    "invariants": _invariants,      # I1
    "power": _power,                # Q11
    "power-budget": _power_budget,  # Q14: what each power net makes against what it draws
    "logistic": _logistic,          # Q11, Y12
    "wires": _wires,                # Y6, Y7
    "ground": _ground,              # Z9: only with the ground the script hands over
}


def checks(design, layout, *, run=None, catalog=None, ground=None) -> Checked:
    """Run the named checks (default: every one of ``CHECKS``) and gather their findings.
    ``ground``: a terrain the script hands over for the ground check (Z9); without one that
    check finds nothing."""
    names = tuple(CHECKS) if run is None else tuple(run)
    found = []
    for n in names:
        found.extend(CHECKS[n](design, layout, catalog, ground=ground) if n == "ground"
                     else CHECKS[n](design, layout, catalog))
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

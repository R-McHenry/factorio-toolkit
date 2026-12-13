"""Patches: script code placed after a named step, applied again on every build (B14, B15, S7).

A patch names its target by its cell relative to the enclosing module, together with the kind it
expects there. A patch that finds nothing, or something else, at its target is reported by name
on every build; it is never skipped silently (B15). Patching a piece the toolkit laid seeds that
piece (S7); anything a patch changes is the player's (B12).
"""
from __future__ import annotations

from dataclasses import dataclass

from ..report import Finding, Result

__all__ = ["Patched", "patch", "MISS"]

MISS = "patch-miss"


@dataclass(frozen=True)
class Patched(Result):
    layout: object = None
    hit: bool = False
    name: str = ""


def patch(layout, design, name: str, *, module: str, cell, expect: str, set=None, replace=None,
          remove: bool = False, catalog=None) -> Patched:
    """Apply one patch to a layout.

    ``module`` is the path of the enclosing module; ``cell`` is ``(x, y)`` in that module's own
    cells (G21); ``expect`` is the prototype name or entity type expected there. ``set`` changes
    attributes, ``replace`` the prototype name, ``remove`` takes the entity out. The changed
    piece carries ``patch=<name>`` and, if the toolkit laid it, becomes a seed (S7).
    """
    if catalog is None:
        from ..facts.catalog import Catalog
        catalog = Catalog.load()                                # the supported game's (B14)
    node = design.node(module)
    target = node.cell(*cell).in_(layout.node)
    e = layout.at(catalog, target.xy(layout.node))
    if e is None or (e.name != expect and _type(e, catalog) != expect):
        found = "nothing" if e is None else e.name
        f = Finding(MISS, name, f"expected {expect} at {cell[0]},{cell[1]} of {module or 'the top'}"
                                f", found {found}", step="patch")
        _miss(name)
        return Patched(layout=layout, hit=False, name=name, findings=(f,), lines=(f.text(),))
    if remove:
        out = layout.with_entities(remove=[e.key])
    else:
        from ..layout.record import Entity
        changes = dict(set or {})
        changes["patch"] = name
        if e.owned_by == "toolkit":
            changes.update(own="player", seed="1")              # S7
        ne = e.with_attrs(**changes)
        if replace:
            ne = Entity(ne.key, replace, ne.piece, ne.attrs)
        out = layout.with_entities(add=[ne])
    return Patched(layout=out, hit=True, name=name)


def _type(e, catalog):
    """The catalog's entity type of ``e.name`` (a patch may expect a type, B14); None when the
    catalog does not know the name."""
    try:
        return catalog.entity(e.name).get("type")
    except KeyError:
        return None


def _miss(name):
    from .context import current
    run = current()
    if run is not None:
        run.misses.append(name)

# TEST: B14 a patch is applied again on every build and names its target by module cell and kind
# TEST: B15 a patch that finds nothing or something else is reported by name on every build
# TEST: S7 a patched toolkit piece stands as a seed in the next build

"""Patches: script code placed after a named step, applied again on every compile (B14, B15, S7).

A patch names its target by its cell relative to the enclosing module, together with the kind it
expects there. A patch that finds nothing, or something else, at its target is reported by name
on every compile; it is never skipped silently (B15). Patching a piece the toolkit placed seeds that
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
    hit: bool = False               # every target found what it expected
    name: str = ""
    missed: tuple = ()              # the targets that missed, ((x, y), expect) each, in call order


def patch(layout, design, name: str, *, module: str, cell=None, expect: str | None = None,
          targets=None, set=None, replace=None, remove: bool = False, catalog=None) -> Patched:
    """Apply one patch to a layout: one step, whatever the number of its targets.

    ``module`` is the path of the enclosing module. A target is a cell ``(x, y)`` in that
    module's own cells (G21) and the prototype name or entity type expected there: one target
    as ``cell=`` and ``expect=``, or several as ``targets=[((x, y), expect), ...]``. ``set``
    changes attributes, ``replace`` the prototype name, ``remove`` takes the entity out; the same
    change is made at every target that finds what it expects. Each changed piece carries
    ``patch=<name>`` and, if the toolkit placed it, becomes a seed (S7). Each target that finds
    nothing or something else is a ``patch-miss`` finding under the patch's name, naming its
    cell (B15); the others are still applied.
    """
    from ..report import Misuse
    if (targets is None) == (cell is None and expect is None):
        raise Misuse("patch: name one target as cell= and expect=, or several as targets=")
    if targets is None:
        if cell is None or expect is None:
            raise Misuse("patch: a target is a cell and the kind expected there (B14)")
        targets = (((cell[0], cell[1]), expect),)
    else:
        try:
            targets = tuple(((int(c[0]), int(c[1])), str(x)) for c, x in targets)
        except (TypeError, ValueError, IndexError):
            raise Misuse("patch: targets= is a list of ((x, y), expected kind)") from None
        if not targets:
            raise Misuse("patch: targets= names no target")
    if catalog is None:
        from ..facts.catalog import Catalog
        catalog = Catalog.load()                                # the supported game's (B14)
    node = design.node(module)
    hits, missed, findings = {}, [], []
    for c, want in targets:
        target = node.cell(*c).in_(layout.node)
        e = layout.at(catalog, target.xy(layout.node))
        if e is None or (e.name != want and _type(e, catalog) != want):
            found = "nothing" if e is None else e.name
            missed.append((c, want))
            findings.append(Finding(MISS, name, f"expected {want} at {c[0]},{c[1]} of "
                                                f"{module or 'the top'}, found {found}",
                                    step="patch"))
            continue
        hits.setdefault(e.key, e)
    if remove:
        out = layout.with_entities(remove=list(hits)) if hits else layout
    else:
        from ..layout.record import Entity
        new = []
        for e in hits.values():
            changes = dict(set or {})
            changes["patch"] = name
            if e.owned_by == "toolkit":
                changes.update(own="player", seed="1")          # S7
            ne = e.with_attrs(**changes)
            if replace:
                ne = Entity(ne.key, replace, ne.piece, ne.attrs)
            new.append(ne)
        out = layout.with_entities(add=new) if new else layout
    return Patched(layout=out, hit=not missed, name=name, missed=tuple(missed),
                   findings=tuple(findings), lines=tuple(f.text() for f in findings))


def _type(e, catalog):
    """The catalog's entity type of ``e.name`` (a patch may expect a type, B14); None when the
    catalog does not know the name."""
    try:
        return catalog.entity(e.name).get("type")
    except KeyError:
        return None


# TEST: B14 a patch is applied again on every compile and names its target by module cell and kind
# TEST: B15 a patch that finds nothing or something else is reported by name on every compile
# TEST: S7 a patched toolkit piece stands as a seed in the next compile
# TEST: B14 B17 one patch over many targets is one step and one saved result; each miss is named

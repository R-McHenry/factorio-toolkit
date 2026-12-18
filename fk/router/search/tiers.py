"""fkcore.tiers: a belt tier per connector (CORE-V2.md "Tier per connector", Rory).

The tiers come from what the design asks of every lane: the flow solver's required flows with the
machines at V1's nominal rates and no capacities (``fkcore.routed.required``), so a lane that binds
today still shows what it would carry. Every belt, underground pair and splitter on a net gets:

- ``minimize``: the slowest allowed tier whose lane carries its required flow (the fastest allowed
  where none does: ``too-thin`` reports it after);
- ``maximize``: the fastest allowed tier, on every one that carries anything;
- ``yellow``: only yellow, what the router places.

``minimize`` and ``maximize`` never put an entity below the tier it has (its name in the layout
passed in) unless ``downgrade``, so a recompile with slightly different flows keeps what is built.
``yellow`` is asked for and sets yellow wherever the tunnel allows.

Budgets (``{"red": 10}``): at most that many entities gain a tier. Where a mode wants more, the ones
with the highest required ratio gain it and the rest take the next allowed tier down. An entity
that already has the tier keeps it, over the budget if need be (a note says so). The flow peaks
between the last driver and the first consumer, so on a line of drills into furnaces the red belts
land in the middle (Rory's test case).

An underground pair changes tier as one and counts as two. A tier reaches its underground's
``max_distance`` (5, 7, 9, 11 tiles), and a pair never gets one that falls short of its tunnel.
After that the pairing is checked as the game does it (``connect.graph``, old names against new):
where a change would give an underground another partner or none (a yellow pair turned red with a
red entrance between its ends), both ends of that pair, and of any pair it would now involve, go
back to their old names, until the pairing matches. A Literal's entities are pinned and keep
theirs, and so does an underground whose partner is pinned; entities on no net (a cover's, a
claim's) are not touched. Pure.
"""
from __future__ import annotations

from dataclasses import replace

from . import rows as fkpmod

__all__ = ["TIERS", "FAMILY", "tier_of"]

TIERS = ("yellow", "red", "blue", "turbo")
FAMILY = {
    "transport-belt": ("transport-belt", "fast-transport-belt", "express-transport-belt",
                       "turbo-transport-belt"),
    "underground-belt": ("underground-belt", "fast-underground-belt", "express-underground-belt",
                         "turbo-underground-belt"),
    "splitter": ("splitter", "fast-splitter", "express-splitter", "turbo-splitter"),
}
_INDEX = {name: (kind, i) for kind, names in FAMILY.items() for i, name in enumerate(names)}
_EPS = 1e-6


def tier_of(name):
    """(family, tier index) of a belt-type prototype, or None."""
    return _INDEX.get(name)



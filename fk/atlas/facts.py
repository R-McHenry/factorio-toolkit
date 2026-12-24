"""The game's figures for the names a bundle uses, from fk's own catalog."""
from __future__ import annotations

import json
from functools import lru_cache

__all__ = ["facts"]


@lru_cache(maxsize=1)
def _pack() -> dict:
    from ..facts import pack
    with open(pack.path("catalog.json"), encoding="utf-8") as f:
        return json.load(f)


def _sides(rows) -> list:
    return [[i["name"], i.get("amount")] for i in rows]


def facts(names) -> dict:
    """``names``: the entities the map holds. Every recipe comes along: a page draws what a
    plan's stock and charts name too."""
    doc = _pack()
    names = set(names)
    return {"game": doc["version"],
            "entities": {e["name"]: {k: v for k, v in e.items() if k not in ("name", "collision_box")}
                         for e in doc["entities"] if e["name"] in names},
            "recipes": {r["name"]: {"seconds": r["energy"], "in": _sides(r["ingredients"]),
                                    "out": _sides(r["products"])} for r in doc["recipes"]}}

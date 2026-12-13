"""Circuit settings are ``set`` lines and nothing else (Y8, M28).

Every circuit setting is a ``set`` on a named entity, written as the game's blueprint has the
field. The toolkit puts in parameters and signal names and interprets nothing else: selector
combinators, a recipe set by a signal and requests set by a signal are fields like any other.
"""
from __future__ import annotations

import json

from ..lang import syntax as S

__all__ = ["fill", "text_of", "reads_logistic"]


def fill(value, signals: dict):
    """A ``set`` value as written, with each bare word that names a signal of the design
    replaced by its game signal, all through its structure. Parameters and expressions are left
    for elaboration, which evaluates them next."""
    # TEST: Y8 a field the toolkit has never seen passes through unchanged
    if isinstance(value, S.Word):
        return signals.get(value.text, value)
    if isinstance(value, S.Raw):
        return S.Raw(fill(value.value, signals))
    if isinstance(value, dict):
        return {k: fill(v, signals) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return type(value)(fill(v, signals) for v in value)
    return value


def text_of(value) -> str:
    """A filled value as an entity attribute holds it: a word or a number as itself, a
    structure as compact JSON with sorted keys."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, sort_keys=True, separators=(",", ":"))
    return str(value)


def reads_logistic(entity) -> bool:
    """Does an entity carry a condition on the logistic network (Y12)? It needs no wire, and is
    reported as needing logistic cover."""
    for k, v in entity.attrs:
        if "connect_to_logistic_network" in k and str(v).lower() not in ("false", "0", ""):
            return True
        if "logistic_condition" in k or "connect_to_logistic_network\":true" in str(v):
            return True
    return False

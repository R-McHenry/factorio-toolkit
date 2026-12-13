"""Circuit settings are ``set`` lines and nothing else (Y8, M28).

Every circuit setting is a ``set`` on a named entity, written as the game's blueprint has the
field. The toolkit puts in parameters and signal names and interprets nothing else: selector
combinators, a recipe set by a signal and requests set by a signal are fields like any other.
"""
from __future__ import annotations

__all__ = ["fill", "reads_logistic"]


def fill(value, env: dict, signals: dict):
    """A ``set`` value with ``$param`` and signal names replaced, all through its structure."""
    # STUB: walk dicts, lists and strings; a word that names a design signal becomes its game
    # signal; an Expr is evaluated
    # TEST: Y8 a field the toolkit has never seen passes through unchanged
    raise NotImplementedError


def reads_logistic(entity) -> bool:
    """Does an entity carry a condition on the logistic network (Y12)? It needs no wire, and is
    reported as needing logistic cover."""
    # STUB: the blueprint fields connect_to_logistic_network / logistic_condition
    raise NotImplementedError

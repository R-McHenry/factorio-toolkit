"""The ``elaborate`` step: source and parameter values -> the design (B8; M3-M30; R1, R3, R4).

What it does, in order:

1. **Parameters** (M8-M12): the top file's parameters take the script's values, then each
   instance's module takes its arguments. Every expression is evaluated per instance. A
   parameter with no default and no value is reported by name, with every expression that
   depends on it, and what depends on it is left out of the design; nothing is picked (M11).
   Every parameter and expression is reported with its value (M12, ``Design.values``).
2. **Instances** (M5-M7, G8-G10): kinds are resolved (a ``kind`` line fills parameters), each
   instance gets its path (M3), its node (G21) and its area (M13, G25). A ``Stack`` is expanded
   by ``fk.design.stack`` (M21), a ``Literal`` by ``fk.design.literal`` (M27).
3. **Ports** (M16-M20): each module's ports become ``Port`` values in the instance's node. A
   port that stands on a machine takes its ask from the Literal's entity (M20, A2).
4. **Nets** (M23-M25, M14): each net's connections are resolved to port paths. A reference that
   reaches past a port into a module is refused with the line to write (M14, M4). Nets that
   meet at a port are joined (``Net.joined``).
5. **Power** (M19, M26): ``fk.design.power`` gives each power port its net id.
6. **Circuits** (Y1-Y8): signals are claimed (``fk.circuits.signals``), wires resolved to
   connectors (``fk.circuits.wires``), settings put on the Literal's entities (M28, R4).
7. **Seeds and words** (S4, S5): ``seed`` lines become ``Design.seeds``; ``unroute`` and
   ``hold`` are recorded on the design.
8. **Free data** (M30) is gathered by path and given no meaning.

A design problem is a finding (B16). Only source that cannot be read raises (J6).
"""
from __future__ import annotations

from .model import Design

__all__ = ["elaborate"]


def elaborate(source, params: dict | None = None, *, catalog=None) -> Design:
    """Source -> ``Design``.

    ``source`` is a path to a ``.fk`` file or a ``fk.design.source.Source``. ``params`` gives
    values to the top file's parameters (M8, M11); the ratio calculator may have filled them
    (K24). ``catalog`` is the game's data (default: the supported game's).
    """
    # STUB: the eight passes above
    # TEST: R1 the design holds what was declared and no cell, piece or inserter the player did not write
    # TEST: R3 nothing procedural is accepted in source
    # TEST: R4 a setting written on the player's own entity is on that entity in Design.layout
    # TEST: M5 M7 an instance's parameters override its kind's
    # TEST: M6 no kind but a module, a Stack or a Literal elaborates
    # TEST: M13 a module's box cells may be expressions
    # TEST: M14 a ref that reaches past a port is refused; holds with and without a stated area
    # TEST: M16 M17 edge and cell ports resolve to the module's own cells
    # TEST: M20 a port on a machine carries the ask of the machine's recipe, modules and beacons
    # TEST: M23 every connection of a net is a port, by path
    # TEST: M28 a set's value may be a parameter or an expression
    # TEST: M30 data reaches the script with the thing's path and changes no other field
    # TEST: G26 elaborating at turns 0-3 gives designs that are exact rotations
    raise NotImplementedError

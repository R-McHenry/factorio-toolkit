"""``Stack<cell=Module, n=COUNT>``: COUNT instances of one module in a line (M21, M22).

The module's mating ports come in pairs, and each pair meets when one cell stands after another.
The step from one cell to the next follows from the mating: it is the move that puts the next
cell's ``in`` port of each pair on the edge of this cell's ``out`` port (G16). The Stack's origin
is its first cell's origin; cell k's path is ``<stack>/<k>``.

A cell's other ports are named by index: ``s[k].p``, ``s[-1].p`` for the last cell, ``s[*].p``
for every cell. A port that neither mates nor is named by a net is reported as a warning (M22).
"""
from __future__ import annotations

__all__ = ["mating", "step_of", "expand", "index"]


def mating(module_ports) -> tuple:
    """The mating pairs of a cell module's ports: ((out port, in port), ...). Two edge ports mate
    when they carry the same items on opposite sides, one ``out`` and one ``in``."""
    # STUB: pair the ports; report a module with no pair as a finding (the step is unknown)
    raise NotImplementedError


def step_of(pairs):
    """The step from one cell to the next, in the Stack's own cells, from its mating pairs. Every
    pair must give the same step; a disagreement is a finding."""
    # STUB: out edge's far cell minus in edge's cell, for each pair
    raise NotImplementedError


def expand(stack_instance, cell_module, n: int):
    """The Stack's cell instances, the nets its mated pairs make, and the findings."""
    # STUB: n instances at k * step; one net for each mated pair between cell k and k+1
    # TEST: M21 the step between cells follows from the mating and from nothing else
    # TEST: M21 a Stack turned by rot r grows from its origin, turned
    raise NotImplementedError


def index(ref_index, n: int) -> tuple:
    """The cells an index names: ``k``, ``-1`` for the last, ``"*"`` for every cell (M22)."""
    if ref_index == "*":
        return tuple(range(n))
    k = ref_index if ref_index >= 0 else n + ref_index
    if not 0 <= k < n:
        raise IndexError(f"cell [{ref_index}] of a Stack of {n}")
    return (k,)

# TEST: M22 s[k].p, s[-1].p and s[*].p; an unmated, unnamed port is a warning

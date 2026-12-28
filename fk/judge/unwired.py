"""Circuit wires of the design that the layout does not have (J12).

The judge reads no circuit (J8): a wire the script never placed leaves a gate as open as its pieces are, and nothing
else would say so. So the design's wires with an end no wire row of their colour reaches are one warning, which
changes no verdict.
"""
from __future__ import annotations

from ..report import Finding

#: wires named in the finding
NAMED = 8


def findings(design, layout) -> tuple:
    # TEST: J12 tests/test_judge_unwired.py
    has = {}                                    # colour -> the entities a wire row of it ends at
    for w in layout.wires:
        for end in (w.a, w.b):
            has.setdefault(w.colour, set()).update((end, end.rpartition(".")[0]))
    bare = []
    for path, net in sorted((getattr(design, "wires", None) or {}).items()):
        ends = {e.entity for e in net.drivers + net.readers}
        if len(ends) > 1 and not ends <= has.get(net.colour, set()):
            bare.append(f"{path} ({net.colour})")
    if not bare:
        return ()
    more = f" and {len(bare) - NAMED} more" if len(bare) > NAMED else ""
    return (Finding("unwired", "design", f"{len(bare)} circuit wire{'s' if len(bare) != 1 else ''} of the design "
                    f"{'are' if len(bare) != 1 else 'is'} not in this layout: {', '.join(bare[:NAMED])}{more}",
                    step="judge", warning=True,
                    advice="place_wires(design, layout) puts them in, before the layout is written; without them what "
                           "they switch stays as its pieces are"),)

"""The layouts a compile writes (B3, B4, I1, L3).

A compile produces one or more layouts, its reports and a verdict; applying a layout to a real
game is a separate command, outside the script (B3). A script may write any number of layouts
from one routed design, each holding the instances it names by path (B4, ``fk.layout.ops
.select``). The writer refuses a layout that breaks an invariant (I1).
"""
from __future__ import annotations

from dataclasses import dataclass

from ..report import Result

__all__ = ["Written", "write_layout"]


@dataclass(frozen=True)
class Written(Result):
    path: str = ""
    entities: int = 0
    sha: str = ""


def write_layout(layout, path: str, *, catalog=None) -> Written:
    """Write a layout's canonical text to ``path``. Raises ``InvariantError`` for a layout that
    breaks an invariant: the only thing that stops a compile by itself (I1, J6)."""
    import hashlib
    from ..layout import text
    from ..facts import catalog as catmod
    cat = catalog or catmod.Catalog.load()
    # Y13: the toolkit joins every pole it places, so a script never wires poles by hand
    import dataclasses
    from ..circuits.copper import wires_of
    copper = wires_of(layout, cat)
    if copper or any(w.colour == "copper" for w in layout.wires):
        others = tuple(w for w in layout.wires if w.colour != "copper")
        layout = dataclasses.replace(layout, wires=others + tuple(copper))
    out = text.dumps(layout, cat)
    import os
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    from ..force import stated
    from ..layout import made as mademod
    made = mademod.of(layout.node)
    if made is not None:                    # L6: the design it came from, as a comment
        if made.research is None and stated() is not None:
            made = dataclasses.replace(made, research=stated().research)
        head, _, rest = out.partition("\n")
        out = f"{head}\n{mademod.line(made, folder)}\n{rest}"
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(out)
    return Written(path=path, entities=len(layout.entities),
                   sha=hashlib.sha256(out.encode()).hexdigest(),
                   lines=(f"wrote {path}: {len(layout.entities)} entities",))

# TEST: B3 a compile's outputs are layouts, reports and a verdict; nothing touches a game

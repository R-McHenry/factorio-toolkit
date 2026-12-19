"""What holds items its net does not carry: the belts, hands and machines of a reading that are
left with another net's or another recipe's items, as a list a removal takes (X11) and as the
plan lines that order them out. Uses only ``fk.api`` (B18).

    from fk.api import elaborate, read_layout, read_reading
    from scripts.fresh import fresh
    design = elaborate("factory.fk")
    layout = read_layout("factory.fkp", design)
    f = fresh(read_reading("base.json"), layout, design, at=(0, 0, 0), paste="factory.fkp")
    print("\\n".join(f.lines))             # what holds what, and why it does not belong
    print("\\n".join(f.plan))              # decon lines, and the paste that puts each back

A function of the reading (X2): each entity is matched to the layout entity on its cell with
its name and so to its net (X4). An entity ordered out goes to storage with what it holds; the
next paste of the layout puts it back, empty.

- a belt, underground belt or splitter: an item on a lane that no net it carries has;
- a hand: an item in its hand that its net does not carry, or that the machine it drops into
  does not take;
- a machine with a recipe: an item in it that its recipe neither takes nor makes (its modules
  and its fuel are its own).

A carrier with no net of the design and a machine with no recipe are not judged; ``unjudged``
counts those that hold items.
"""
from __future__ import annotations

import dataclasses
import os
import sys

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fk.api import Catalog, hand_cells, reading_nets

from scripts._common import net_items, nets_of, plural

BELTS = ("transport-belt", "underground-belt", "splitter")
MACHINES = ("assembling-machine", "furnace", "rocket-silo")
#: inventories of a machine that are its own whatever its recipe: a label holding one of these
_OWN = ("module", "fuel", "burnt")


@dataclasses.dataclass(frozen=True)
class Stale:
    """One entity that holds what does not belong: its key in the layout (its reading key when
    the layout has none there), name, origin cell and box in the game, its net, the items that
    do not belong as ((item, count), ...), and why."""
    key: str
    name: str
    cell: tuple
    box: tuple
    net: str | None
    holds: tuple
    why: str


@dataclasses.dataclass(frozen=True)
class Fresh:
    """What ``fresh`` returns. ``entities`` is the list a removal takes (X11): ((cell, name),
    ...) rows. ``plan`` is the plan lines that order them out (``decon`` of each one's own
    box), then the paste when ``paste`` names the layout's file."""
    rows: tuple = ()
    entities: tuple = ()
    plan: tuple = ()
    lines: tuple = ()
    unjudged: int = 0


def _recipe_items(cat, recipe):
    row = cat.recipe(recipe)
    return ({i["name"] for i in row.get("ingredients", ())},
            {i["name"] for i in row.get("products", ())})


def _sum(pairs) -> tuple:
    tot = {}
    for item, n in pairs:
        tot[item] = tot.get(item, 0) + n
    return tuple(sorted(tot.items()))


def fresh(reading, layout, design, *, at=(0, 0, 0), paste=None, catalog=None) -> Fresh:
    """The entities of ``reading`` that hold items their net does not carry. ``layout`` is the
    design's layout as pasted at ``at`` = (x, y, rot); ``paste`` its file's path, for the plan
    line that puts back what the ``decon`` lines order out."""
    cat = catalog or Catalog.load()
    r = reading_nets(reading, layout, at=at, catalog=cat)
    rl = r.layout
    rows, unjudged = [], 0

    def recipe_of(key):
        """The recipe a machine of the reading is to craft: the layout's where the layout has
        the machine, else the one it stands with."""
        s = r.seen.get(key)
        mine = layout.entities.get(s.key) if s is not None and s.key else None
        rec = (mine.attr("recipe") if mine is not None else None) or rl.entities[key].attr("recipe")
        return rec if rec and cat.has_recipe(rec) else None

    order = sorted(rl.entities.items(), key=lambda kv: (rl.xy(kv[1])[1], rl.xy(kv[1])[0], kv[0]))
    for key, e in order:
        s = r.seen.get(key)
        if s is None or s.state != "standing" or not s.holds:
            continue
        kind = cat.kind(e.name)
        nets = [n for n in nets_of(s.net) if n in design.nets]
        wrong, why = (), ""
        if kind in BELTS:
            on = [(i, n) for label, i, n in s.holds if str(label).startswith("lane")]
            if not on:
                continue
            if not nets:
                unjudged += 1
                continue
            carried = net_items(design, "|".join(nets))
            wrong = _sum((i, n) for i, n in on if i not in carried)
            why = f"{'|'.join(nets)} carries {', '.join(sorted(carried)) or 'nothing'}"
        elif kind == "inserter":
            held = [(i, n) for label, i, n in s.holds if label == "hand"]
            if not held:
                continue
            carried = net_items(design, "|".join(nets)) if nets else None
            takes, into = None, None
            pd = hand_cells(e.name, rl.xy(e), rl.dir(e), e.attrs)
            fed = rl.at(cat, tuple(pd[1])) if pd is not None else None
            if fed is not None and cat.kind(fed.name) in MACHINES and recipe_of(fed.key):
                takes, into = _recipe_items(cat, recipe_of(fed.key))[0], fed
            if carried is None and takes is None:
                unjudged += 1
                continue
            off = [(i, n) for i, n in held if carried is not None and i not in carried]
            if off:
                why = f"{'|'.join(nets)} carries {', '.join(sorted(carried)) or 'nothing'}"
            else:
                off = [(i, n) for i, n in held if takes is not None and i not in takes]
                if off:
                    why = (f"{into.name} at {rl.xy(into)[0]},{rl.xy(into)[1]} crafts "
                           f"{recipe_of(into.key)}, which takes {', '.join(sorted(takes))}")
            wrong = _sum(off)
        elif kind in MACHINES:
            inside = [(i, n) for label, i, n in s.holds
                      if label != "fluid" and not any(w in str(label) for w in _OWN)]
            if not inside:
                continue
            rec = recipe_of(key)
            if rec is None:
                unjudged += 1
                continue
            takes, makes = _recipe_items(cat, rec)
            wrong = _sum((i, n) for i, n in inside if i not in takes and i not in makes)
            why = f"it crafts {rec}"
        else:
            continue
        if wrong:
            cell = tuple(rl.xy(e))
            rows.append(Stale(s.key or key, e.name, cell, tuple(cat.box(e.name, cell, rl.dir(e))),
                              s.net, wrong, why))
    plan = []
    for x in rows:
        plan.append("decon {},{},{},{}    # {} {}: {}".format(
            *x.box, x.name, x.key, " ".join(f"{i}={n:g}" for i, n in x.holds)))
    if rows and paste:
        if len(at) > 2 and int(at[2]) % 4:
            # a plan pastes a file at its own cells, never turned
            plan.append(f"# then paste {paste} again as it stands, turned {int(at[2]) % 4}: "
                        f"a plan's paste does not turn a file")
        else:
            plan.append(f"paste {paste} @{int(at[0])},{int(at[1])}")
    lines = [f"fresh: {plural(len(rows), 'entity')} of {len(rl.entities)} "
             f"{'holds' if len(rows) == 1 else 'hold'} what does not belong"
             + (f"; {unjudged} holding items not judged (no net of the design, or no recipe)"
                if unjudged else "")]
    for x in rows:
        lines.append(f"  {x.name} {x.cell[0]},{x.cell[1]} {x.key}: "
                     + " ".join(f"{i}={n:g}" for i, n in x.holds) + f"; {x.why}")
    return Fresh(tuple(rows), tuple((x.cell, x.name) for x in rows), tuple(plan), tuple(lines),
                 unjudged)


def _example():
    """Corpus ``sushi-red`` as it stands after its mixed belt carried iron plate: three belts
    with plate on a lane, a hand holding plate, and an assembler with plate left in it."""
    from fk.api import Layout, Node, Reading, Seen, elaborate, read_layout
    from scripts._common import corpus
    d = elaborate(corpus("sushi-red"))
    lay = read_layout(os.path.join(os.path.dirname(corpus("sushi-red")), "layout.fkp"), d)
    rl = Layout(name="reading", node=Node("reading"))
    ents, seen = [], {}
    holds = {"~mix/b3": (("lane1", "copper-plate", 3), ("lane2", "iron-plate", 2)),
             "~mix/b4": (("lane1", "iron-plate", 4),),
             "~mix/b9": (("lane1", "iron-gear-wheel", 4), ("lane2", "copper-plate", 4)),
             "~packs/b1": (("lane1", "iron-plate", 1),),
             "~mix/i1": (("hand", "iron-plate", 1),),
             "~mix/i0": (("hand", "copper-plate", 1),),
             "a1/m/m": (("crafter_input", "copper-plate", 2), ("crafter_input", "iron-plate", 6),
                        ("crafter_modules", "speed-module", 2)),
             "a2/m/m": (("crafter_input", "iron-gear-wheel", 2),
                        ("crafter_output", "automation-science-pack", 1))}
    for k, e in lay.entities.items():
        x, y = lay.xy(e)
        rk = f"?/{x + 10},{y + 20},{e.name}"
        ents.append(rl.entity(rk, e.name, x + 10, y + 20, lay.dir(e),
                              tuple(a for a in e.attrs if a[0] == "recipe")))
        seen[rk] = Seen(holds=holds.get(k, ()))
    reading = Reading((0, 0, 40, 40), 0, "nauvis", rl.with_entities(add=ents), seen)
    f = fresh(reading, lay, d, at=(10, 20, 0), paste="corpus/sushi-red/layout.fkp")
    print("\n".join(f.lines))
    print("the list a removal takes:", list(f.entities))
    print("\n".join(f.plan))


if __name__ == "__main__":
    _example()

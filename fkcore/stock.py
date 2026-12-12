"""fkcore.stock: a layout's bill and the network's stock, as plain functions for a build script.

The same counts ``report_bom`` and the build's stock lines use (``fkcore.material``), without a
step around them::

    from fkcore import power, stock
    got = power.poles(lay, b.cat)
    short = stock.short(got.bill, stock.read(b.root))   # {} when it fits

Nothing here reads a game: :func:`read` is the last saved read (``out/stock.json``, which a paste,
a build with the game link or ``fk material --stock --live`` keeps; else ``out/avail.json``'s
counts), and None when there is none.

:func:`over` (5.0.23) is what the cover steps (``cover robots``, ``cover power``) say of their
own entities, and what a script says of ``robots.ports`` / ``power.poles``: the items a step
laid that take the layout past the stock. exp10 (12-09): a chest outside every logistic area
made the cover lay a sixth roboport on a kit of five, and the build said nothing::

    got = robots.ports(lay, b.cat, mode="logistic")
    lay = lay.with_(got)
    for o in stock.over(lay, b.cat, stock.read(b.root), laid=got.new):
        print(o.text("robots.ports"))
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .material import Stock, _at, _short, bill_of, item_of, last_stock, num

__all__ = ["bill", "read", "short", "over", "Over", "Stock"]


def bill(layout, cat):
    """{item: count} of what ``layout`` builds (a Layout, or an iterable of entities): the item
    that places each built row; a DNP row is not built and not counted."""
    ents = layout.entities.values() if hasattr(layout, "entities") else layout
    return bill_of(cat, ents)


def read(game_folder):
    """The last saved stock of the game folder (``material.last_stock``): a ``Stock``
    (``.items`` {item: count}, ``.where()`` says how old), or None when nothing was read."""
    return last_stock(game_folder)


def short(bill, stock):
    """{item: missing} of ``bill`` against ``stock`` (a ``Stock`` or {item: count}); empty when
    it fits. An item a partial read did not read is not called short, and with no stock (None)
    nothing is known short: ``{}`` (say so with ``stock is None``)."""
    if isinstance(stock, dict):
        stock = Stock(dict(stock))
    return _short(bill, stock)


@dataclass
class Over:
    """One item a step laid past the stock. ``count``: the layout's built rows of it that the stock
    has to give (``basis`` ``kit``: every built row, the stock being the tick-0 kit; ``new``: the
    rows new against the committed layout); ``stock``: what the stock holds; ``over``: how many
    of the step's own (``laid``, their keys) are past it, at most all of them."""
    item: str
    count: int
    stock: int
    over: int
    basis: str
    laid: list = field(default_factory=list)

    def text(self, step, why=""):
        """``cover robots: 6 roboports laid, stock 5: 1 over the kit (WHY)``."""
        what = "laid" if self.basis == "kit" else "new against the committed layout"
        word = "the kit" if self.basis == "kit" else "the stock"
        return (f"{step}: {num(self.count)} {_plural(self.item, self.count)} {what}, stock "
                f"{num(self.stock)}: {num(self.over)} over {word}"
                + (f" ({why})" if why else "")
                + ("; the count is every built row of the layout, the kit's own standing ones "
                   "too (the build reads no standing entities)" if self.basis == "kit" else ""))


def _plural(item, n):
    return item if n == 1 or item.endswith("s") else item + "s"


def over(layout, cat, stock, *, laid, previous=None):
    """[Over] of the items ``laid`` takes ``layout`` past ``stock``, one per item, by item.

    ``layout``: the layout with them (a Layout, or its entities). ``laid``: the entities the step
    or tool laid (``result.new``, a cover's own rows). ``stock``: a ``Stock`` (``read``) or
    None (nothing is known over). Read at tick 0 (the kit: nothing of the design stands yet),
    every built row of the layout counts against it; else the rows new against ``previous``
    (the committed layout: what stands, or was laid from an earlier stock), every row when
    there is none. An item the stock did not read is not called over. DNP rows are not built
    and not counted. Pure."""
    if stock is None:
        return []
    if isinstance(stock, dict):
        stock = Stock(dict(stock))
    ents = list(layout.entities.values() if hasattr(layout, "entities") else layout)
    built = [e for e in ents if not (e.attrs or {}).get("dnp")]
    mine = {}
    for e in laid:
        if (e.attrs or {}).get("dnp"):
            continue
        mine.setdefault(item_of(cat, e.name), []).append(e.key)
    kit = stock.tick == 0
    if kit or previous is None:
        basis_rows = built
    else:
        old = previous.entities.values() if hasattr(previous, "entities") else previous
        have = {_at(e) for e in old}
        basis_rows = [e for e in built if _at(e) not in have]
    counts = bill_of(cat, basis_rows)
    out = []
    for item in sorted(mine):
        if not stock.has(item):
            continue
        n, s = counts.get(item, 0), stock.get(item)
        if n > s:
            out.append(Over(item, n, s, min(n - s, len(mine[item])),
                            "kit" if kit else "new", sorted(mine[item])))
    return out

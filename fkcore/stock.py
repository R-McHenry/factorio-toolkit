"""fkcore.stock: a layout's bill and the network's stock, as plain functions for a build script.

The same counts ``report_bom`` and the build's stock lines use (``fkcore.material``), without a
step around them::

    from fkcore import power, stock
    got = power.poles(lay, b.cat)
    short = stock.short(got.bill, stock.read(b.root))   # {} when it fits

Nothing here reads a game: :func:`read` is the last saved read (``out/stock.json``, which a paste,
a build with the game link or ``fk material --stock --live`` keeps; else ``out/avail.json``'s
counts), and None when there is none.
"""
from __future__ import annotations

from .material import Stock, _short, bill_of, last_stock

__all__ = ["bill", "read", "short", "Stock"]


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

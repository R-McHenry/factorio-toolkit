"""Set names: one name for several items wherever items are listed (N12, N13, M35).

- ``all`` is every item (no fluid: a fluid is no item and rides no belt);
- ``fuel`` is every fuel, ``fuel CATEGORY`` the fuels of one category (``fuel chemical``);
- either may carry quality: ``all@rare`` is the rare items only, ``all@rare..legendary`` the
  rare, epic and legendary ones. A bare set name includes every quality, so ``all@normal`` is the
  normal items only. (The bare name including every quality, and the range form, are details NOT
  confirmed by the owner: NOTES.md, "Sushi nets, buffers, set names".)

An item at another quality is another item (M35): ``iron-plate`` is the normal plate,
``iron-plate@rare`` the rare one, and a set name includes an item by its name and its quality.

The written name is kept wherever it was written (a port's items, an entity's ``fuel``) for
reports; matching reads it through :func:`covers` and :func:`expand` (N13).
"""
from __future__ import annotations

from . import facts as _facts
from . import quality as _quality

__all__ = ["SET_WORDS", "is_set", "parse", "covers", "covers_any", "expand", "takes_all",
           "fuels_of"]

#: the set names (N12)
SET_WORDS = ("all", "fuel")


def is_set(name) -> bool:
    """True for a set name as written: ``all``, ``fuel``, ``fuel chemical``, ``all@rare``,
    ``all@rare..legendary``."""
    head = str(name).split(" ", 1)[0].split(_quality.SEP, 1)[0]
    return head in SET_WORDS


def parse(name) -> tuple:
    """A set name -> (word, category or None, qualities or None). ``qualities`` None: every
    quality. Raises ValueError for a quality that is none, or a range that runs downward."""
    text = str(name).strip()
    word, _, rest = text.partition(" ")
    cat = None
    q = ""
    if _quality.SEP in word:
        word, _, q = word.partition(_quality.SEP)
    rest = rest.strip()
    if rest:
        if _quality.SEP in rest:
            rest, _, q2 = rest.partition(_quality.SEP)
            q = q or q2
        cat = rest.strip() or None
    if word not in SET_WORDS:
        raise ValueError(f"{name} is no set name ({', '.join(SET_WORDS)})")
    if cat is not None and word != "fuel":
        raise ValueError(f"{name}: only fuel takes a category (fuel chemical)")
    if not q:
        return word, cat, None
    lo, dots, hi = q.partition("..")
    names = _quality.names()
    for x in (lo, hi) if dots else (lo,):
        if x not in names:
            raise ValueError(f"{name}: {x} is no quality ({', '.join(names)})")
    if not dots:
        return word, cat, (lo,)
    a, b = names.index(lo), names.index(hi)
    if b < a:
        raise ValueError(f"{name}: a range of qualities runs from the lower to the higher "
                         f"({hi}..{lo} is written {lo}..{hi})")
    return word, cat, tuple(names[a:b + 1])
    # TEST: N12 `all`, `fuel`, `fuel chemical`, `all@rare` and `all@rare..legendary` parse;
    #       `all@nothing` and `all@legendary..rare` raise


def fuels_of(category=None) -> dict:
    """{fuel item: its category} from the game's facts, of one category or all."""
    rows = _facts.load()["fuels"]
    return {k: r.get("category") for k, r in rows.items()
            if category is None or r.get("category") == category}


def _canon(k) -> str:
    try:
        return _quality.canon(str(k))
    except _quality.QualityError:
        return str(k)


def _fluid(name, catalog) -> bool:
    if catalog is None:
        return False
    try:
        return bool(catalog.is_fluid(name))
    except Exception:
        return False


def covers(entry, item, catalog=None) -> bool:
    """True when ``entry`` (an item or a set name) takes or gives ``item`` (N13)."""
    if not is_set(entry):
        return _canon(entry) == _canon(item)
    try:
        word, cat, quals = parse(entry)
    except ValueError:
        return False
    name, q = _quality.split(item)
    if is_set(name):
        return False
    if quals is not None and q not in quals:
        return False
    if word == "all":
        return not _fluid(name, catalog)
    return name in fuels_of(cat)
    # TEST: N13 `all` covers iron-plate and iron-plate@rare; `all@normal` covers iron-plate only;
    #       `fuel` covers coal and wood, not iron-ore; `fuel chemical@rare` covers coal@rare only


def covers_any(entries, item, catalog=None) -> bool:
    """True when any of ``entries`` covers ``item``."""
    return any(covers(e, item, catalog) for e in entries)


def takes_all(entries, items, catalog=None) -> tuple:
    """The items of ``items`` that none of ``entries`` covers (empty: it takes every one)."""
    return tuple(i for i in items if not covers_any(entries, i, catalog))


def expand(entry, catalog=None) -> tuple:
    """The items a set name stands for (N12): what writing them out would give. ``all`` needs
    the catalog's item names; an item that is no set name stands for itself."""
    if not is_set(entry):
        return (str(entry),)
    word, cat, quals = parse(entry)
    if word == "fuel":
        names = sorted(fuels_of(cat))
    else:
        if catalog is None:
            raise ValueError("all: writing out every item needs the catalog")
        catalog.is_item("")                     # fills the catalog's item names
        names = sorted(n for n in catalog._items if not _fluid(n, catalog))
    qs = quals if quals is not None else tuple(_quality.names())
    return tuple(_quality.key(n, q) for n in names for q in qs)

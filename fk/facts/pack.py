"""The data set a run reads its facts from (F3) (env ``FK_PACK``; a ``pack`` file only for an explicit
``cwd`` argument; default: the base data set) and the facts about it that are not prototypes.

A data set is one folder of facts read from one game with one mod set. The base data set is
``fk/facts/data`` itself (Factorio 2.1.27, base with elevated-rails, quality and space-age on);
another is ``fk/facts/data/packs/<name>/``, written by the tools that read a game
(``python tools/read_facts.py --set NAME --mods-dir DIR`` and the others, ``tools/factgame.py``)
and selected by ``FK_PACK=NAME``. This is the one selection mechanism: every reader in
``fk.facts`` (and the few outside it that read a data file) asks :func:`path` for its file. The
whole of ``fk/facts/data`` can move into a repository of its own (a submodule that branches per
mod set) without a change here beyond ``DATA``.

A file a named data set lacks is taken from the base data set (:func:`path`), and
:func:`missing` lists such files: measurements that take long to repeat (cliffs, pumps) can be
shared while the prototypes (catalog, facts, fluid boxes, blueprint fields, research) are read
fresh for each mod set.

A data set may hold ``pack.json``, written by hand:

    {"landfill": "sand-3", "landfill_item": "landfill-sand", "mods_dir": "C:\\fk-mods\\sb-mods-21"}
        the tile that makes water ground (the one a game paste places by itself) and the item that
        places it (default: the tile's name, as in the base game's landfill); ``mods_dir``, the
        folder on this machine holding the set's mods; ``inserter_vectors``: every inserter takes
        its own pickup and drop vectors (Bob's adjustable inserters, ``fk.facts.arms``)

With ``landfill`` set, water is ground that costs landfill. Unset: the base game. Read at call
time, so a test can set the variable; module-level paths taken at import (``catalog.DEFAULT_PATH``
and the like) follow the variable as it was when ``fk`` was first imported. Pure, stdlib only.
"""
import json
import os

__all__ = ["DATA", "FILES", "name", "set_dir", "path", "sets", "missing", "facts", "landfill",
           "landfill_item"]

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

#: the files of a data set and the tool that writes each (``python tools/<tool>.py``)
FILES = {
    "catalog.json": "read_catalog",
    "fluidboxes.json": "read_catalog",
    "facts.json": "read_facts",
    "prototype-types.json": "read_facts",
    "replace-groups.json": "read_facts",
    "blueprint_fields.json": "read_blueprint_fields",
    "research.json": "read_research",
    "platform.json": "read_platform",
    "module_inventories.json": "read_module_inventories",
    "cliffs.json": "read_cliffs",
    "cliff_blocks.json": "read_cliff_blocks",
    "pump_rule.json": "read_pump_rule",
    "recipe-tags.json": None,          # written by hand
    "balancers": None,                 # balancer layouts, carried
}


def name(cwd=None):
    """The data set's name, or None for the base data set (the default). Env ``FK_PACK`` chooses
    one; a ``pack`` file in the folder ``cwd`` does too, only where a caller passes ``cwd``
    explicitly."""
    if "FK_PACK" in os.environ:
        return os.environ["FK_PACK"] or None
    if cwd is None:
        return None
    try:
        with open(os.path.join(cwd, "pack"), encoding="utf-8") as fh:
            return fh.read().strip() or None
    except OSError:
        return None


def set_dir(n=None):
    """The folder of data set ``n`` (None: the base data set)."""
    return os.path.join(DATA, "packs", n) if n else DATA


def path(*parts):
    """A file of the chosen data set; where that set lacks it, the base data set's."""
    n = name()
    if n:
        own = os.path.join(set_dir(n), *parts)
        if os.path.exists(own):
            return own
    return os.path.join(DATA, *parts)


def sets():
    """The names of the data sets beside the base one."""
    d = os.path.join(DATA, "packs")
    return sorted(x for x in os.listdir(d) if os.path.isdir(os.path.join(d, x))) \
        if os.path.isdir(d) else []


def missing(n=None):
    """The files of :data:`FILES` that data set ``n`` (default: the chosen one) does not hold and
    takes from the base data set. The base data set misses nothing it was given."""
    n = n if n is not None else name()
    if not n:
        return []
    return [f for f in FILES if not os.path.exists(os.path.join(set_dir(n), f))]
    # TEST: F3 a data set holding only catalog.json lists every other file as missing, and
    #       path() of a missing file is the base data set's


def facts():
    """The data set's ``pack.json``, {} for the base data set or a set without one."""
    p = os.path.join(set_dir(name()), "pack.json") if name() else None
    if not p or not os.path.exists(p):
        return {}
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def landfill():
    """The landfill tile that turns water into ground in this data set, or None (water blocks)."""
    return facts().get("landfill") or None


def landfill_item():
    """The item that places the landfill tile (what a layout's bill counts), or None."""
    f = facts()
    return f.get("landfill_item") or f.get("landfill") or None

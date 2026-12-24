"""What every tool that reads facts from a game shares: its options, its private game and where
it writes.

    ap = argparse.ArgumentParser(...)
    factgame.options(ap)
    o = ap.parse_args(argv)
    with factgame.game(o, "research") as g:      # a private planner game, stopped afterwards
        text = g.lua("rcon.print(...)")
    factgame.write_json(o, "research.json", doc)  # into the chosen data set, or --out

Where a tool writes (one selection mechanism, the data set, F3; :mod:`fk.facts.pack`):

- no ``--set``: the base data set, ``fk/facts/data`` (base game + the built-in mods);
- ``--set NAME``: the data set ``NAME``, ``fk/facts/data/packs/NAME``, which a compile selects with
  env ``FK_PACK=NAME``;
- ``--out DIR``: any folder instead (a check, a diff against the stored files).

The game: a private planner game (``fk.planner.game``: the ``lab`` surface on the ``lab`` force,
every technology researched) under ``--folder`` (default ``.game/<tool>-<random>``), on ports
the OS has free, started with no window and stopped by its pid. ``--mods-dir`` is a folder whose
files (mod zips and a ``mod-list.json``) are copied into the game's mods folder first: another
mod set. Without it the base game with elevated-rails, quality and space-age on, the set the
stored facts were read with. ``--attach FOLDER`` uses a planner already running there and leaves
it running. Handlers live only in the planner's scenario; no tool registers one (X15).
"""
from __future__ import annotations

import contextlib
import json
import os
import shutil
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

__all__ = ["ROOT", "options", "out_dir", "out_path", "game", "write_json", "write_readable", "mods_of"]


def options(ap):
    """Add the shared options to an ``argparse`` parser."""
    ap.add_argument("--factorio", default=os.environ.get("FK_FACTORIO"),
                    help="the game's executable (default: env FK_FACTORIO or the Steam install)")
    ap.add_argument("--set", dest="data_set", default=None,
                    help="write into the data set NAME (fk/facts/data/packs/NAME; a compile selects "
                         "it with FK_PACK=NAME); default: the base data set")
    ap.add_argument("--out", default=None, help="write into this folder instead")
    ap.add_argument("--folder", default=None,
                    help="the private game's folder (default .game/<tool>-<random>, removed after)")
    ap.add_argument("--mods-dir", default=None,
                    help="a folder of mods (zips and mod-list.json) for another mod set")
    ap.add_argument("--attach", default=None, help="a running planner's folder to use")
    ap.add_argument("--keep", action="store_true", help="keep the game's folder")
    return ap


def out_dir(o) -> str:
    """The folder a tool writes into, made if missing."""
    from fk.facts import pack
    d = os.path.abspath(o.out) if o.out else pack.set_dir(o.data_set)
    os.makedirs(d, exist_ok=True)
    return d


def out_path(o, name: str) -> str:
    return os.path.join(out_dir(o), name)


def write_json(o, name: str, doc, *, indent=1, sort_keys=True) -> str:
    """Write ``doc`` as ``name`` in the chosen folder, keys sorted (unless ``sort_keys`` is false:
    a document built in the order it should read) and LF-terminated. -> the path."""
    p = out_path(o, name)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, indent=indent, sort_keys=sort_keys)
        f.write("\n")
    return p


def write_readable(o, name: str, doc, *, width: int = 100) -> str:
    """Write ``doc`` as ``name`` with keys sorted, a list or table on one line where it fits in
    ``width`` columns and one entry to a line where it does not: a file people read and diff."""
    def fmt(v, ind=0, lead=0):
        flat = json.dumps(v, sort_keys=True)
        if not isinstance(v, (dict, list)) or not v or len(flat) + ind + lead <= width:
            return flat
        pad = " " * (ind + 1)
        if isinstance(v, list):
            return "[\n" + ",\n".join(pad + fmt(x, ind + 1) for x in v) + "\n" + " " * ind + "]"
        rows = [pad + json.dumps(k) + ": " + fmt(v[k], ind + 1, len(json.dumps(k)) + 2)
                for k in sorted(v)]
        return "{\n" + ",\n".join(rows) + "\n" + " " * ind + "}"
    p = out_path(o, name)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(fmt(doc) + "\n")
    return p


@contextlib.contextmanager
def game(o, prefix: str):
    """A private planner game for one tool's reads; stopped by its pid afterwards (unless
    attached), its folder removed unless ``--keep`` or ``--folder`` was given."""
    from fk.game.server import game_root
    from fk.planner import game as pgame
    folder, g, made = None, None, False
    try:
        if o.attach:
            g = pgame.attach(o.attach, factorio=o.factorio)
        else:
            if o.folder:
                folder = os.path.abspath(o.folder)
                os.makedirs(folder, exist_ok=True)
            else:
                os.makedirs(game_root(), exist_ok=True)
                folder = tempfile.mkdtemp(prefix=f"{prefix}-", dir=game_root())
                made = True
            if o.mods_dir:
                mods = os.path.join(folder, "mods")
                os.makedirs(mods, exist_ok=True)
                for f in os.listdir(o.mods_dir):
                    src = os.path.join(o.mods_dir, f)
                    if os.path.isfile(src):
                        shutil.copy2(src, os.path.join(mods, f))
                    elif os.path.exists(os.path.join(src, "info.json")):    # an unpacked mod
                        os.symlink(os.path.realpath(src), os.path.join(mods, f))
            g = pgame.start(folder, factorio=o.factorio)
            if o.mods_dir:
                g.rcon.sock.settimeout(100)              # a big mod set makes one read long
        yield g
    finally:
        if g is not None and folder is not None:
            g.stop()
        if made and not o.keep:
            for _ in range(40):
                shutil.rmtree(folder, ignore_errors=True)
                if not os.path.exists(folder):
                    break
                time.sleep(0.25)


def mods_of(g) -> dict:
    """{mod: version} of the game's active mods: every data file records what it was read with."""
    return json.loads(g.lua("rcon.print(helpers.table_to_json(script.active_mods))").strip())

"""Faster FK construction observations for Kilnway. Run as kw_field.py.

Only the three entity-set fields of a construction Look are projected from
the position rows. All action, timing, scheduling and full view paths stay
native. Every call rereads the game. Only geometric conversions are cached.
"""
from dataclasses import replace
from functools import lru_cache
import sys
from types import SimpleNamespace
from unittest.mock import patch

from fk.facts.catalog import Catalog
from fk.geom import boundary
import kw_field as field


@lru_cache(maxsize=1)
def _catalog():
    return Catalog.load()


@lru_cache(maxsize=65536)
def _cell(name, x, y, direction):
    cat = _catalog()
    if not cat.has_entity(name) or cat.is_rail(name):
        return None
    size = cat.size(name)
    try:
        return boundary.from_game(x, y, size, direction if size != (1, 1) else None)
    except ValueError:
        return None


def project(dump, tag, ghosts, standing, facing):
    """Match fk.game.read.from_rows and fk.planner.play._look_of.

    Ghost and ordered-out entries can have the same cell and name. The two
    sets are independent, and facing requires neither ghost nor ordered out.
    """
    kinds = set()
    for r in dump.get('rows') or ():
        name = r['n']
        d = int(r.get('d') or 0)
        pos = _cell(name, r['x'], r['y'], d)
        if pos is None:
            kinds.add('skipped')
            continue
        pos += tag
        if r.get('g'):
            ghosts.add((pos, name))
            kinds.add('ghost')
        else:
            standing.add((pos, name))
            if r.get('dec'):
                kinds.add('ordered')
            else:
                facing.add((pos, name, d))
                kinds.add('standing')
    return frozenset(kinds)


def _raw_rows(dump, box=None, *, catalog=None):
    return dump


def observed(game, play, row, pending):
    by_surface = {}
    for cell, _ in pending:
        by_surface.setdefault(cell[2] if len(cell) > 2 else None, []).append(cell)
    ghosts, standing, facing, cases = set(), set(), set(), set()
    for surface, points in by_surface.items():
        xs, ys = zip(*((p[0], p[1]) for p in points))
        area = min(xs)-1, min(ys)-1, max(xs)+1, max(ys)+1
        target = field.driver.on_surface(game, surface)
        # Reuse the exact existing kw_field query, bypassing only from_rows.
        with patch.object(field.gread, 'from_rows', _raw_rows):
            dump = field.positions(target, area)
        kinds = project(dump, (surface,) if surface else (), ghosts, standing, facing)
        cases.add((target.surface, surface, kinds))
    # Delegate interval fields and any requested probes to FK without a
    # second entity query. Nothing is changed on the actual Play object.
    no_sites = SimpleNamespace(pending_built=frozenset, _leaves=play._leaves)
    base = field._look(game, no_sites, row)
    return replace(base, ghost_cells=frozenset(ghosts), standing_cells=frozenset(standing),
                   standing_facing=frozenset(facing)), frozenset(cases)


_checked = set()


def look(game, play, row):
    pending = play.pending_built()
    if not pending:
        return field._look(game, play, row)
    result, cases = observed(game, play, row, pending)
    if cases not in _checked:
        previous = field.field_look(game, play, row)
        full = field._look(game, play, row)
        if result != full or previous != full or field.driver._look_of is field._look:
            field.driver._look_of = field._look
            print('Construction projection differed, using stock FK.', flush=True)
            return full
        _checked.add(cases)
        print('Construction projection matched FK and kw_field', cases, flush=True)
    return result


def install():
    _checked.clear()
    _cell.cache_clear()
    _catalog.cache_clear()
    field.driver._look_of = look
    field.cp.resume_point = field.recent


if __name__ == '__main__':
    install()
    sys.exit(field.main(['sim','play','kilnway.plan','--folder','../.game/ember',
                         '--new-record','--record',*sys.argv[1:]]))

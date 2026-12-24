"""Faster FK construction observations for Kilnway. Run as kw_field.py.

Use FK's native construction observation. Reuse a paused reading across
consecutive deliveries. FK retains scheduling and recording.
Inventory is always refreshed after a command. An unchanged construction
footprint can be reused for consecutive deliveries on a single paused tick.
"""
from contextvars import ContextVar
from dataclasses import replace
from functools import lru_cache
import sys
from types import SimpleNamespace
from unittest.mock import patch

from fk.facts.catalog import Catalog
from fk.geom import boundary
from fk.planner import conditions, glance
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


_paused = ContextVar('kilnway_paused_geometry', default=None)


def geometry(game, pending):
    """Account for the precise area on each surface, including shrinking stamps."""
    cache = _paused.get()
    by_surface = {}
    for cell, _ in pending:
        by_surface.setdefault(cell[2] if len(cell) > 2 else None, []).append(cell)
    boxes = set()
    for surface, points in by_surface.items():
        xs, ys = zip(*((p[0], p[1]) for p in points))
        area = min(xs)-1, min(ys)-1, max(xs)+1, max(ys)+1
        boxes.add((surface, area))
    key = (id(game), frozenset(boxes))
    if cache is not None and key in cache:
        return cache[key]
    ghosts, standing, facing, cases = set(), set(), set(), set()
    for surface, area in boxes:
        target = field.driver.on_surface(game, surface)
        # Reuse the exact existing kw_field query, bypassing only from_rows.
        with patch.object(field.gread, 'from_rows', _raw_rows):
            dump = field.positions(target, area)
        kinds = project(dump, (surface,) if surface else (), ghosts, standing, facing)
        cases.add((target.surface, surface, kinds))
    result = (frozenset(ghosts), frozenset(standing), frozenset(facing), frozenset(cases))
    if cache is not None:
        cache.clear()
        cache[key] = result
    return result


def observed(game, play, row, pending):
    ghosts, standing, facing, cases = geometry(game, pending)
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


_native_look = field.driver.Play.look
_native_unbuilt = field.driver.unbuilt
_sample = field.record.sample


class StampChecks:
    """Give native unbuilt only the facings an individual stamp can query.

    FK rebuilds a direction map for each strict paste. Index a frozen set
    once per observation, keyed by the full cell (including any surface)
    and name. Ghost, removal and upgrade checks still see all their rows.
    """
    def __init__(self):
        self.rows = None
        self.index = {}

    def __call__(self, state, look):
        rows = look.standing_facing
        if not state.intended or not isinstance(rows, frozenset) or len(rows) <= len(state.intended):
            return _native_unbuilt(state, look)

        if rows is not self.rows:
            index = {}
            for row in rows:
                key = row[:2]
                index[key] = None if key in index else row
            self.rows, self.index = rows, index

        facing = set()
        for pieces in (state.intended, state.turned or ()):
            for cell, name, _ in pieces:
                key = cell, name
                if key in self.index:
                    row = self.index[key]
                    if row is None:
                        # Conflicting directions. Preserve FK's original iteration order.
                        return _native_unbuilt(state, look)
                    facing.add(row)
        return _native_unbuilt(state, replace(look, standing_facing=frozenset(facing)))


class PendingSample:
    """An action's post-command reading, used only if FK consults it."""
    def __init__(self, game):
        self.game = game
        self.row = None

    def __getattr__(self, attr):
        if self.row is None:
            self.row = _sample(self.game)
        return getattr(self.row, attr)


def same_tick(play, tick, read, act):
    """One paused tick. Every command invalidates the preceding observation.

    The driver replaces its private sample after each act. No time passes
    between consecutive commands. Let the next condition or built check take
    the sample it needs. Interval rows and recorded reads stay on native FK.
    """
    current = None
    tiles = {}

    def observe():
        nonlocal current
        if current is None:
            current = read()
        return current

    def perform(action):
        nonlocal current
        current = None
        # carry.lua only sets item-request proxies, explicitly skipped by
        # read.lua. Inventory and requests still come from a new sample.
        # Default to invalidating all surfaces for unfamiliar commands.
        if action.word not in ('carry', 'read', 'wire'):
            tiles.clear()
        with patch.object(field.record, 'sample', PendingSample):
            return act(action)

    pieces = glance.pieces

    def paused_pieces(game, wanted):
        # FK can return nearby cells too. Match the entire query, even if
        # one pending stamp has just finished and the new set is smaller.
        key = ('pieces', getattr(game, 'pid', id(game)), game.surface,
               game.force, frozenset(wanted))
        if key not in tiles:
            tiles[key] = pieces(game, wanted)
        return tiles[key]

    scope = _paused.set(tiles)
    try:
        with patch.object(field.driver, 'unbuilt', StampChecks()), \
             patch.object(glance, 'pieces', paused_pieces):
            return _native_look(play, tick, observe, perform)
    finally:
        _paused.reset(scope)


_asks = lru_cache(maxsize=8192)(conditions.asks_of)


def install():
    _checked.clear()
    _cell.cache_clear()
    _catalog.cache_clear()
    # Pending pieces now come from FK directly. The older position-only
    # projection above remains available to the offline comparison tests.
    field.driver._look_of = field._look
    conditions.asks_of = _asks
    field.cp.resume_point = field.recent
    field.driver.Play.look = same_tick


if __name__ == '__main__':
    install()
    sys.exit(field.main(['sim','play','kilnway.plan','--folder','../.game/ember',
                         '--new-record','--record',*sys.argv[1:]]))

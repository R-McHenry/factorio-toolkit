"""Offline parity check for Kilnway's deferred samples in FK's Play driver."""
from dataclasses import replace
import unittest
from unittest.mock import patch

import kw_looks as kw
from fk.game.write import Changed
from fk.planner.conditions import Look
from fk.planner.play import Play, State


PLAN = """[
    when have iron-plate >= 5
    carry iron-plate 2 in @1,1
    carry iron-plate 2 in @1,1
    when free iron-plate == 1
    arm: paste inserter @4,5 N
    when ghosts inserter >= 1
    when built arm
    carry iron-plate 1 in @1,1
]"""
ARM = ((4, 5), 'inserter')


def replay(step):
    """Model the private post-action row in FK's look_at with immutable snapshots."""
    play = Play(PLAN, 0)
    world = Look(stock={'iron-plate': 5})
    samples, reads, actions, states = [], [], [], []
    record = kw.field.record

    def sample(game):
        samples.append(game.tick)
        return game

    def read():
        reads.append(tick)
        return Look(tick=row.tick, stock=row.stock, owed=row.owed, ghosts=row.ghosts,
                    ghost_cells=row.ghost_cells, standing_cells=row.standing_cells,
                    standing_facing=row.standing_facing)

    def act(action):
        nonlocal row, world
        actions.append((tick, action.word))
        change = Changed(call=action.word, tick=tick)
        if action.word == 'carry':
            owed = world.owed.get('iron-plate', 0) + int(action.args[1])
            world = replace(world, owed={'iron-plate': owed})
        else:
            world = replace(world, ghosts={'inserter': 1}, ghost_cells=frozenset([ARM]))
            change = replace(change, pasted=((*ARM, 'unit'),), intended=((*ARM, 0),))
        row = record.sample(world)
        return change

    with patch.object(record, 'sample', sample), patch.object(kw, '_sample', sample):
        for tick, facing in [(0, None), (600, 4), (1200, 0)]:
            if facing is not None:
                world = replace(world, tick=tick, ghosts={}, ghost_cells=frozenset(),
                                standing_cells=frozenset([ARM]),
                                standing_facing=frozenset([(*ARM, facing)]))
            row = record.sample(world)
            ended = step(play, tick, read, act)
            states.append((ended, play.next_look(tick), play.snapshot(),
                           play.names['arm'].built, play.pending_built()))
    return (actions, states), samples, reads


class StampChecksTest(unittest.TestCase):
    def test_strict_stamp_keeps_turns_pipe_and_surface(self):
        ghost = (1, 1), 'inserter'
        ordered = (2, 1), 'transport-belt'
        upgraded = (3, 1), 'transport-belt'
        turned = (4, 1), 'underground-belt'
        pipe = (5, 1), 'pipe'
        remote = (4, 5, 'ship'), 'inserter'
        missing = (6, 1), 'inserter'
        refused = (7, 1), 'inserter'
        state = State(None, (), pasted=frozenset([ghost, missing]),
                      ordered=frozenset([ordered, turned, pipe]), upgrading=frozenset([upgraded]),
                      turned=frozenset([(*turned, 0), (*pipe, 0)]),
                      intended=((*ghost, 0), (*ARM, 0), (*remote, -1), (*missing, 0), (*refused, 0)))
        rows = {(*ARM, 4), (*remote, 8), (*turned, 4), (*pipe, 8), (*upgraded, 0)}
        rows.update(((i, 2), 'transport-belt', 4) for i in range(20))
        look = Look(ghost_cells=frozenset([ghost]), standing_facing=frozenset(rows),
                    standing_cells=frozenset([ordered, upgraded, turned, pipe, ARM, remote]))
        check = kw.StampChecks()
        expected = kw._native_unbuilt(state, look)
        self.assertEqual({kind for kind, *_ in expected},
                         {'ghost', 'ordered out', 'upgrade', 'turned', 'direction', 'missing', 'refused'})
        with patch.object(kw, '_native_unbuilt', wraps=kw._native_unbuilt) as native:
            self.assertEqual(check(state, look), expected)
            narrowed = native.call_args.args[1].standing_facing
            self.assertEqual(narrowed, {(*ARM, 4), (*remote, 8), (*turned, 4), (*pipe, 8)})
        # The same paused tick can now have a new set of directions.
        rows.remove((*turned, 4))
        rows.add((*turned, 0))
        changed = replace(look, standing_facing=frozenset(rows))
        self.assertNotEqual(kw._native_unbuilt(state, changed), expected)
        self.assertEqual(check(state, changed), kw._native_unbuilt(state, changed))

    def test_ambiguous_direction_preserves_native_order(self):
        state = State(None, (), pasted=frozenset([ARM]), intended=((*ARM, 0),))
        look = Look(standing_facing=frozenset([(*ARM, 0), (*ARM, 8)]))
        expected = kw._native_unbuilt(state, look)
        with patch.object(kw, '_native_unbuilt', wraps=kw._native_unbuilt) as native:
            self.assertEqual(kw.StampChecks()(state, look), expected)
            self.assertIs(native.call_args.args[1], look)


class SameTickTest(unittest.TestCase):
    def test_burst_and_strict_construction(self):
        expected, samples, reads = replay(kw._native_look)
        actual, deferred, cached = replay(kw.same_tick)
        self.assertEqual(expected, actual)
        actions, states = actual
        self.assertEqual(actions, [(0, 'carry'), (0, 'carry'), (0, 'paste'), (1200, 'carry')])
        self.assertEqual([s[3] for s in states], [None, None, 1200])
        self.assertTrue(states[-1][0])
        self.assertLess(len(deferred), len(samples))
        # Current FK already performs one read per action in this sequence.
        # The separate burst test counts expensive native geometry queries.
        self.assertLessEqual(len(cached), len(reads))

    def test_only_delivery_geometry_survives_on_one_tick(self):
        from types import SimpleNamespace
        game = SimpleNamespace(surface='nauvis')
        original = [(ARM[0], ARM[1])]
        extra = [((25, 9), 'pipe')]
        ship = [((25, 9, 'ship'), 'pipe')]

        def check_burst(play, tick, read, act):
            prev = kw.geometry(game, original)
            for word in ('carry', 'wire', 'read'):
                act(SimpleNamespace(word=word))
                self.assertIs(prev, kw.geometry(game, original))
            for word in ('paste', 'decon', 'upgrade', 'turn', 'game', 'anything-new'):
                act(SimpleNamespace(word=word))
                new = kw.geometry(game, original)
                self.assertIsNot(prev, new)
                prev = new
            self.assertIsNot(prev, kw.geometry(game, extra))
            self.assertIsNot(kw.geometry(game, extra), kw.geometry(game, ship))

        with patch.object(kw, '_native_look', check_burst), \
             patch.object(kw.field.driver, 'on_surface', return_value=game), \
             patch.object(kw.field, 'positions', return_value={'rows': []}) as raw:
            for t in (0, 300):
                kw.same_tick(None, t, Look, lambda action: None)
                self.assertIsNone(kw._paused.get())
            self.assertEqual(raw.call_count, 18)

    def test_native_pieces_for_exact_query_on_one_paused_tick(self):
        from types import SimpleNamespace
        game = SimpleNamespace(pid=10, surface='nauvis', force='player')
        ship = SimpleNamespace(pid=10, surface='ship', force='player')
        other = SimpleNamespace(pid=10, surface='nauvis', force='enemy')
        wanted = {ARM, ((1, 2), 'pipe')}
        calls = []

        def read(target, sites):
            calls.append((target.surface, target.force, frozenset(sites)))
            return (frozenset(), frozenset(sites), frozenset())

        def burst(play, tick, observe, act):
            query = kw.glance.pieces
            self.assertIs(observe(), observe())
            row = query(game, wanted)
            for word in ('carry', 'wire', 'read'):
                before = observe()
                act(SimpleNamespace(word=word))
                self.assertIsNot(observe(), before)
                self.assertIs(query(game, set(wanted)), row)
            for target, cells in ((game, {ARM}), (ship, wanted), (other, wanted)):
                self.assertIsNot(query(target, cells), row)
            for word in ('paste', 'decon', 'turn', 'upgrade', 'game'):
                act(SimpleNamespace(word=word))
                new = query(game, wanted)
                self.assertIsNot(row, new)
                row = new

        with patch.object(kw.glance, 'pieces', read), patch.object(kw, '_native_look', burst):
            for t in (0, 300):
                kw.same_tick(None, t, Look, lambda action: None)
                self.assertIs(kw.glance.pieces, read)
            self.assertEqual(len(calls), 18)

    def test_failed_action_restores_sample(self):
        def fail(action):
            raise RuntimeError('interrupted')

        original = kw.field.record.sample
        checker = kw.field.driver.unbuilt
        with self.assertRaisesRegex(RuntimeError, 'interrupted'):
            kw.same_tick(Play('carry iron-plate 1 in @1,1', 0), 0, Look, fail)
        self.assertIsNone(kw._paused.get())
        self.assertIs(kw.field.record.sample, original)
        self.assertIs(kw.field.driver.unbuilt, checker)


if __name__ == '__main__':
    unittest.main()

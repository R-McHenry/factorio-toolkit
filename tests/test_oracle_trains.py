"""Trains on a layout in the oracle (O9): where a train is put, what is refused; live, the example networks."""
import os
import unittest
from unittest import mock

from fk.design.elaborate import elaborate
from fk.facts.catalog import Catalog
from fk.oracle import trains as X
from fk.rail import track as T
from fk.rail.lay import lay_tracks
from fk.report import Misuse

LIVE = os.environ.get("FK_LIVE") == "1" and bool(os.environ.get("FK_FACTORIO"))
CAT = Catalog.load()
EXAMPLES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "examples", "rails")


def network(name):
    d = elaborate(os.path.join(EXAMPLES, name + ".fk"))
    return d, lay_tracks(d, d.layout).layout


class Placing(unittest.TestCase):
    def test_O9_the_stops_of_a_layout_and_where_a_train_stands(self):
        d, lay = network("network")
        stops = X.stops_of(lay, CAT)
        self.assertEqual(sorted(stops), ["East", "North", "South"])
        rails = {(e.piece.xy(d.root)) for e in lay.entities.values() if CAT.is_rail(e.name)}
        self.assertTrue(rails)
        (j, _key), = stops["East"]
        cars = X.carriages(j, "LCL")
        self.assertEqual([c[0] for c in cars], ["locomotive", "cargo-wagon", "locomotive"])
        self.assertEqual([c[3] for c in cars], [j.h, j.h, (j.h + 8) % 16])              # the last faces back
        back = T.turn(0, 1, j.h // 4)
        self.assertEqual([(c[1] - j.x) * back[0] + (c[2] - j.y) * back[1] for c in cars], [4, 11, 18])
        self.assertEqual([c[3] for c in X.carriages(j, "L")], [j.h])

    def test_O9_what_is_refused_says_what_to_write(self):
        d, lay = network("network")
        for kw, word in (({"train": "XL"}, "front to back"), ({"train": "CC"}, "front to back"), ({"trains": 4}, "there are 3")):
            with self.assertRaises(Misuse) as got:
                X.run_trains(d, lay, catalog=CAT, **kw)
            self.assertIn(word, str(got.exception))
        one = lay.with_entities(remove=[k for k, e in lay.entities.items() if e.name == "train-stop"][1:])
        with self.assertRaises(Misuse) as got:
            X.run_trains(d, one, catalog=CAT)
        self.assertIn("the layout has 1", str(got.exception))

    def test_O9_how_a_run_is_read(self):
        """A game that says one train arrived twice and the other is held since long."""
        d, lay = network("network")
        said = {"tick": 40000, "no_way": ["East\nNorth"], "arrivals": [{"i": 1, "tick": 20000, "stop": "East"}, {"i": 1, "tick": 21000, "stop": "South"}],
                "trains": [{"i": 1, "state": "wait_station", "since": 19000, "spent": {"on_the_path": 1000, "wait_station": 9000}, "idle": 4000, "x": 0, "y": 0},
                           {"i": 2, "state": "wait_signal", "since": 18000, "spent": {"wait_signal": 10000}, "idle": 0, "x": 7.4, "y": 9}]}

        class Fake:
            version = "2.1"
            __init__ = lambda self, **kw: None                                               # noqa: E731
            __enter__ = lambda self: self                                                    # noqa: E731
            __exit__ = lambda self, *a: False                                                # noqa: E731
            paste = advance = lambda self, *a, **kw: None                                    # noqa: E731

            def _send(self, lua):
                import json
                return json.dumps(said) if "arrivals = d.arrivals" in lua else "[]"
        with mock.patch.object(X, "Oracle", Fake):
            m = X.run_trains(d, lay, trains=2, minutes=5, catalog=CAT)
        self.assertEqual((m.arrivals, m.rate, dict(m.stops)), (2, 0.4, {"East": 1, "North": 0, "South": 1}))
        self.assertEqual({k: round(v, 2) for k, v in m.shares}, {"driving": 0.05, "held at a signal": 0.5, "at a stop": 0.25, "no free stop": 0.2})
        self.assertEqual(m.stuck, ((2, "held at a signal", 300, (7, 9)),))
        self.assertEqual([f.code for f in m.findings], ["train-stuck", "no-way", "stop-unserved"])


@unittest.skipUnless(LIVE, "a real game: set FK_FACTORIO to factorio.exe and FK_LIVE=1")
class LiveTrains(unittest.TestCase):
    def test_O9_RL15_the_examples_serve_every_station(self):
        for name, trains, least in (("network", 2, 6), ("sidings", 3, 6)):
            d, lay = network(name)
            m = X.run_trains(d, lay, trains=trains, minutes=4, catalog=CAT)
            self.assertEqual(m.findings, (), m.lines)
            self.assertGreater(m.rate, least)

    def test_O9_a_train_that_cannot_turn_back(self):
        d, lay = network("network")
        m = X.run_trains(d, lay, trains=1, train="LC", minutes=1, warmup=0.1, catalog=CAT)
        self.assertEqual({f.code for f in m.findings}, {"no-way", "stop-unserved"} | ({"train-stuck"} if m.stuck else set()))


if __name__ == "__main__":
    unittest.main()

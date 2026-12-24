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
        for name, trains, least in (("network", 2, 6), ("sidings", 3, 6), ("tree", 8, 15), ("wall", 9, 15)):
            d, lay = network(name)
            m = X.run_trains(d, lay, trains=trains, minutes=4, catalog=CAT)
            self.assertEqual(m.findings, (), m.lines)
            self.assertGreater(m.rate, least)

    def test_O9_ore_by_train_at_the_rate_that_is_asked(self):
        from fk.api import asks, force, judge, lay_tracks as lay_, measure, merge, place_poles, plan_routes, route, standing_layout
        force("none")
        d = elaborate(os.path.join(EXAMPLES, "ore.fk"))
        t = asks(d)
        p = plan_routes(d, lay_(d, standing_layout(d, None)).layout, t)
        r = route(d, p.layout, t, plan=p)
        self.assertTrue(judge(d, r.layout, t, routed=r).verdict.complete)
        lay = merge(r.layout, place_poles(r.layout).layout)
        orders = "to=Mine:full+20s,Steel:empty+20s fuel=coal:40"
        m = measure(d, lay, t, trains=["at=Mine " + orders])
        self.assertTrue(m.steady)
        self.assertAlmostEqual({x.port: x.got for x in m.rows}[".use"], 8, delta=0.2)
        self.assertIn("train LCL", "\n".join(m.lines))
        with self.assertRaises(Misuse) as got:
            measure(d, lay, t, trains=["at=Mine to=Nowhere:full"])
        self.assertIn("no stop is named Nowhere", str(got.exception))

    def test_X14_the_words_of_the_train_script(self):
        """put, list, orders, stop, go and what each refuses; a crowded line is told."""
        import json
        from fk.oracle.oracle import Oracle, FORCE
        from fk.planner.play import LIBRARY_DIR, lua_args
        d, lay = network("network")
        with open(os.path.join(LIBRARY_DIR, "train.lua"), encoding="utf-8") as f:
            script = f.read()
        with Oracle(name="trains", research="all", catalog=CAT) as o:
            o.paste(lay, design=d)
            call = lambda *w: json.loads(o._send(lua_args([*w, f"force={FORCE}"]) + "\n" + script))      # noqa: E731
            self.assertEqual(call("list"), {"ok": True, "trains": {}})
            for words, why in ((("put", "at=North", "to=North:5s,South:noon"), "noon is no WHEN"), (("put", "at=North", "to=North"), "is not STOP:WHEN"),
                               (("put", "at=North", "to=North:5s", "cars=CC"), "cars=CC"), (("put", "at=X", "to=North:5s"), "no stop is named X"),
                               (("put", "at=North", "to=North:5s", "fuel=stone:3"), "no ITEM:COUNT that burns"),
                               (("put", "at=East", "to=North:5s", "cars=LCCCCCCCCL"), "does not fit"), (("go", "train=9"), "no train 9"), (("x",), "no command x")):
                got = call(*words)
                self.assertFalse(got["ok"])
                self.assertIn(why, got["why"])
            self.assertNotIn("warning", o.train("at=North to=North:2s,South:2s,East:2s"))
            self.assertIn("a train at it", call("put", "at=North", "to=North:2s")["why"])
            o.train("at=South to=North:2s,South:2s,East:2s")
            self.assertIn("room for 3", o.train("at=East to=North:2s,South:2s,East:2s")["warning"])
            one, *_ = rows = call("list")["trains"]
            self.assertEqual(([t["cars"] for t in rows], one["orders"]), (["LCL"] * 3, ["North", "South", "East"]))
            self.assertEqual(call("stop", f"train={one['train']}")["train"]["state"], "manual control")
            self.assertEqual(call("orders", f"train={one['train']}", "to=East:full+10s")["train"]["orders"], ["East"])
            self.assertTrue(call("remove", f"train={one['train']}")["ok"])

    def test_O9_a_train_that_cannot_turn_back(self):
        d, lay = network("network")
        m = X.run_trains(d, lay, trains=1, train="LC", minutes=1, warmup=0.1, catalog=CAT)
        self.assertEqual({f.code for f in m.findings}, {"no-way", "stop-unserved"} | ({"train-stuck"} if m.stuck else set()))


if __name__ == "__main__":
    unittest.main()

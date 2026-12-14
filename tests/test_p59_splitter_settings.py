"""A splitter's settings have one form (L1, L4, X7, F1): the attributes ``input_priority``,
``output_priority`` and ``filter``, named as the game's blueprint names the fields. The router's
search holds them as a ``config`` JSON of its own and converts at its one crossing
(``fk.router.problem.search_attrs`` in, ``layout_attrs`` out); the judge reads the attributes;
the codec writes them as the fields; the game read gives them back, so a layout pasted and read
back compares equal."""
import json
import unittest

from fk.facts.catalog import Catalog
from fk.geom import Node
from fk.judge import carriers
from fk.layout import Layout
from fk.layout.blueprint import to_blueprint, from_blueprint
from fk.router import answer, problem
from fk.router.search import rows as search_rows
from fk.game import read as R, compare as Cm
from tests import _fake_link as F
from tests.test_game_read import at

CAT = Catalog.load()
FILTER = json.dumps({"name": "iron-plate"}, sort_keys=True, separators=(",", ":"))


def lay_of(*rows):
    lay = Layout(name="t", node=Node("t"))
    return lay.with_entities(add=[lay.entity(*r) for r in rows])


def splitter(**attrs):
    return lay_of(("a/s", "splitter", 0, 0, 0, tuple(sorted(attrs.items()))))


class CrossingTest(unittest.TestCase):
    def test_L1_a_priority_the_search_sets_reaches_the_blueprint(self):
        lay = lay_of()
        piece = search_rows.Entity("~n/s0", "splitter", (0, 0), 0,
                                   {"net": "n", "config": json.dumps({"output_priority": "left"})})
        # the search's row read back as the answer reads it, with the layout's own piece
        e = answer._project_entity(type("P", (), {
            "key": piece.key, "name": piece.name, "attrs": piece.attrs,
            "piece": lay.node.piece(0, 0, 0)})(), lay.node)
        self.assertEqual(e.attr("output_priority"), "left")
        self.assertIsNone(e.attr("config"))
        bp = to_blueprint(lay.with_entities(add=[e]), CAT)["blueprint"]["entities"][0]
        self.assertEqual(bp.get("output_priority"), "left")

    def test_L1_a_layout_priority_reaches_the_search_as_its_config(self):
        lay = splitter(net="n", input_priority="right", output_priority="left", filter=FILTER)
        row = problem._row(search_rows, lay.entities["a/s"], lay.node)
        self.assertEqual(json.loads(row.attrs["config"]),
                         {"input_priority": "right", "output_priority": "left",
                          "filter": {"name": "iron-plate"}})
        for k in problem.SPLITTER_FIELDS:
            self.assertNotIn(k, row.attrs)
        # and back again, unchanged
        self.assertEqual(problem.layout_attrs("splitter", row.attrs),
                         dict(lay.entities["a/s"].attrs))

    def test_L1_an_inserter_filter_stays_the_inserters_own(self):
        lay = lay_of(("a/i", "inserter", 0, 0, 0, (("filter", "iron-plate"),)))
        row = problem._row(search_rows, lay.entities["a/i"], lay.node)
        self.assertEqual(row.attrs, {"filter": "iron-plate"})


class JudgeTest(unittest.TestCase):
    def test_F1_a_design_set_priority_is_seen_by_the_judge(self):
        lay = splitter(net="n", output_priority="left")
        self.assertEqual(carriers.graph(lay, CAT).nodes["a/s"].prio, (None, "left"))
        lay = splitter(net="n", input_priority="right")
        self.assertEqual(carriers.graph(lay, CAT).nodes["a/s"].prio, ("right", None))
        self.assertIsNone(carriers.graph(splitter(net="n"), CAT).nodes["a/s"].prio)


class RoundTripTest(unittest.TestCase):
    def test_L4_codec_round_trip(self):
        lay = splitter(net="n", input_priority="right", output_priority="left", filter=FILTER)
        bp = to_blueprint(lay, CAT)
        ent = bp["blueprint"]["entities"][0]
        self.assertEqual((ent.get("input_priority"), ent.get("output_priority"), ent.get("filter")),
                         ("right", "left", {"name": "iron-plate"}))
        back = from_blueprint(bp, CAT, lay.node)
        self.assertEqual(back.entities["a/s"], lay.entities["a/s"])

    def test_X7_pasted_and_read_back_compares_equal(self):
        lay = splitter(input_priority="right", output_priority="left", filter=FILTER)
        ent = to_blueprint(lay, CAT)["blueprint"]["entities"][0]
        fields = {k: ent[k] for k in ("input_priority", "output_priority", "filter")}
        reading = R.from_rows(F.dump(at("splitter", (0, 0), 0, bp=fields)), (0, 0, 4, 4),
                              catalog=CAT)
        got = next(iter(reading.layout.entities.values()))
        self.assertEqual(got.attr("output_priority"), "left")
        self.assertEqual(got.attr("filter"), FILTER)
        c = Cm.compare(reading, lay, catalog=CAT)
        self.assertEqual((c.game_only, c.layout_only, c.differs), ((), (), ()))
        # a priority the game does not have is a difference, named by its field
        other = R.from_rows(F.dump(at("splitter", (0, 0), 0, bp={"input_priority": "right"})),
                            (0, 0, 4, 4), catalog=CAT)
        names = [f[0] for d in Cm.compare(other, lay, catalog=CAT).differs for f in d.fields]
        self.assertEqual(sorted(names), ["filter", "output_priority"])


if __name__ == "__main__":
    unittest.main()

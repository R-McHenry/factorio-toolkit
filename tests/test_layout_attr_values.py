"""A setting given as a value is written as its JSON, and one that is no JSON is refused by name (L2, X10)."""
import unittest

from fk.geom import Node
from fk.layout import Layout, blueprint as B, text
from tests._judgekit import cat

COND = {"first_signal": {"type": "item", "name": "boiler"}, "comparator": "<", "constant": 43}


def one(attrs):
    base = Layout(name="t", node=Node("t"))
    return base.with_entities(add=[base.entity("h", "fast-inserter", 3, 4, 0, attrs)])


class AttrValues(unittest.TestCase):
    def test_L2_a_dict_and_a_bool_are_written_as_json_and_read_back(self):
        lay = one({"logistic_condition": COND, "connect_to_logistic_network": True, "a": "x", "n": 5})
        again = text.loads(text.dumps(lay)).entities["h"]
        self.assertEqual(again.attr("connect_to_logistic_network"), "true")
        self.assertEqual((again.attr("a"), again.attr("n")), ("x", "5"))
        self.assertEqual(B._dec(again.attr("logistic_condition")), COND)

    def test_X10_a_setting_that_opens_as_an_object_and_is_none_is_refused_by_name(self):
        with self.assertRaises(B.CodecError) as got:
            B.to_blueprint(one({"logistic_condition": str(COND)}), cat())
        self.assertIn("h: logistic_condition is not JSON", str(got.exception))


if __name__ == "__main__":
    unittest.main()

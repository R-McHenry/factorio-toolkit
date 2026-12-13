"""The judge on a pair belt whose two lanes are two nets flowing the same way (N3, N13, F1, J1;
router pass 18): a driver owes reaching only the consumers that take an item it gives, and a
pair port's lane owes an item only where a driver of it stands upstream of the port."""
import types
import unittest

from fk.judge import reach as reachmod

from tests import _pass18kit as K


def setUpModule():
    K.force_all()


def tearDownModule():
    K.force_clear()


def conn(role, *items):
    return types.SimpleNamespace(role=role, items=tuple(items), port=f"{role}:{items}")


class Owed(unittest.TestCase):

    def test_N3_a_driver_of_units_owes_nothing_to_a_hand_that_takes_red_circuits(self):
        """N3, N13: in a joined net of several items a driver reaches the consumers of its items."""
        self.assertFalse(reachmod._owed(conn("driver", "processing-unit"),
                                        conn("consumer", "advanced-circuit")))
        self.assertTrue(reachmod._owed(conn("driver", "processing-unit"),
                                       conn("consumer", "processing-unit")))

    def test_N3_a_connection_that_names_no_item_owes_and_is_owed_everything(self):
        self.assertTrue(reachmod._owed(conn("driver"), conn("consumer", "advanced-circuit")))
        self.assertTrue(reachmod._owed(conn("driver", "a"), conn("consumer")))


class OnTheRoute(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.d, cls.t = K.made(K.PU)
        cls.r, cls.j = K.at_round(cls.d, cls.t, 1)

    def test_J1_N3_the_units_are_not_asked_to_reach_the_feeds_upstream(self):
        """N3: no "not connected" from a unit maker to a red circuit feed upstream of it."""
        texts = [f.text() for f in self.j.findings if f.code in ("partly-connected", "no-route")]
        self.assertEqual(texts, [])

    def test_F1_J1_the_heads_empty_right_lane_is_no_leak(self):
        """F1, J1: at the first cell's pair port no unit maker stands upstream: its right lane owes nothing."""
        leaks = [f.text() for f in self.j.findings if f.code == "leak"]
        self.assertEqual(leaks, [])
        net = self.j.of("out")
        self.assertTrue(net.met, self.j.lines)


if __name__ == "__main__":
    unittest.main()

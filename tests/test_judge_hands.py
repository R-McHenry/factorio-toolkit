"""A hand with nothing at one end is a warning (J11)."""
import unittest

from tests._judgekit import design, judge, standing


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


def said(rows):
    d = design('m = Literal<file="m.ent"> @(0, 0)\n', {"m.ent": "\n".join(rows) + "\n"}, head=False)
    return [f for f in judge(d, standing(d)).findings if f.code == "bare-hand"]


CHEST, HAND, TO = "wooden-chest 0,0", "inserter 0,1 N", "wooden-chest 0,2"


class BareHand(unittest.TestCase):
    def test_J11_a_hand_that_puts_down_on_nothing_is_a_warning(self):
        f, = said([CHEST, HAND])
        self.assertTrue(f.warning)
        self.assertIn("1 hand put down where nothing stands: 0,1 at 0,2", f.msg)

    def test_J11_a_hand_that_takes_from_nothing_is_named_too(self):
        f, = said([HAND, TO])
        self.assertIn("take from where nothing stands: 0,1 at 0,0", f.msg)

    def test_J11_a_hand_between_two_chests_is_none(self):
        self.assertEqual(said([CHEST, HAND, TO]), [])


if __name__ == "__main__":
    unittest.main()

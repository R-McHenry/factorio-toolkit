"""A drawn pipe on no net with only one side to it is a warning (J9)."""
import unittest

from tests._judgekit import design, judge, standing


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


PIPES = [f"pipe {x},1" for x in range(8)]
BARE = 'line = Literal<file="line.ent"> @(0, 0)\n'


def loose(rows, src=BARE):
    d = design(src, {"line.ent": "\n".join(rows) + "\n"}, head=False)
    j = judge(d, standing(d))
    return j, [f for f in j.findings if f.code == "loose-pipe"]


class LoosePipe(unittest.TestCase):
    def test_J9_a_line_with_a_pipe_missing_is_two_warnings_and_not_counted(self):
        j, got = loose(PIPES[:4] + PIPES[5:])
        self.assertEqual(len(got), 2)
        self.assertTrue(all(f.warning for f in got))
        self.assertTrue(j.verdict.complete)
        self.assertIn("4 pipes from 0,1", got[0].msg)
        self.assertIn("3 pipes from 5,1", got[1].msg)

    def test_J9_a_line_a_net_is_in_is_none(self):
        src = BARE + ("port a: in water @(0, 1, w) rate=10/s\nport z: out water @(7, 1, e) rate=10/s\n"
                      "net w: a -> z\n")
        self.assertEqual(loose(PIPES, src)[1], [])

    def test_J9_a_run_with_a_tank_is_not_read(self):
        self.assertEqual(loose(["storage-tank 0,0", "pipe 2,1"])[1], [])

    def test_J9_two_boilers_that_nothing_feeds_are_named(self):
        got = loose(["boiler 0,0", "pipe 2,0", "boiler 4,0"])[1]
        self.assertEqual(len(got), 1)
        self.assertIn("(boiler)", got[0].msg)
        self.assertIn("nothing feeds", got[0].msg)


if __name__ == "__main__":
    unittest.main()

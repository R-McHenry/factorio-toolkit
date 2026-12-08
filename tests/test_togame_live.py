"""SPEC B2, B3 against a real game: ``tools/togame_live.py`` as a test.

It starts the laptop's test server twice (about 8 s in all, no window, each killed when its
block ends), so it runs only when asked for: ``FK_LIVE_GAME=1 python -m unittest
tests.test_togame_live``. ``tests/test_togame.py`` holds the same promises on fakes."""
import contextlib
import io
import os
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)


@unittest.skipUnless(os.environ.get("FK_LIVE_GAME") == "1", "starts a game: FK_LIVE_GAME=1")
class LiveTest(unittest.TestCase):
    """SPEC B2, B3: a build writes a layout with no game; fk diff and fk apply take it there."""

    def test_the_written_layout_pasted_diffed_and_held_in_a_real_game(self):
        from tools import togame_live
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = togame_live.main()
        self.assertEqual(code, 0, out.getvalue())
        self.assertIn("9 of 9 hold", out.getvalue())


if __name__ == "__main__":
    unittest.main()

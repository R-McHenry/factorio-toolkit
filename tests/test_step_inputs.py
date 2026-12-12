"""SPEC B17: saved steps are found again by the content of what the build reads. A game read
again at another tick is the same input; the learned overlay the catalog reads is one; a build
whose inputs changed says which."""
import json
import os
import tempfile
import unittest
from unittest import mock

from fkcore import stepstore


def _write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(data if isinstance(data, str) else json.dumps(data))


class StepInputsTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        _write(os.path.join(self.root, "a.fk"), "factory A\n")
        self.learned = os.path.join(self.root, "mine.json")
        _write(self.learned, "{}")
        env = mock.patch.dict(os.environ, {"FK_LEARNED": self.learned})
        env.start()
        self.addCleanup(env.stop)

    def key(self):
        return stepstore.base_key(self.root, fresh=False, force=None)

    def test_read_tick_is_not_an_input(self):
        force = os.path.join(self.root, "out", "force.json")
        _write(force, {"force": "player", "hand": 2, "bulk_hand": 3, "tick": 100})
        first = self.key()
        _write(force, {"force": "player", "hand": 2, "bulk_hand": 3, "tick": 9000})
        self.assertEqual(self.key(), first)
        _write(force, {"force": "player", "hand": 3, "bulk_hand": 3, "tick": 9000})
        self.assertNotEqual(self.key(), first)

    def test_learned_overlay_is_an_input(self):
        first = self.key()
        _write(self.learned, '{"entities": []}')
        self.assertNotEqual(self.key(), first)

    def test_changed_inputs_said(self):
        parts = lambda: stepstore.base_parts(self.root, fresh=False, force=None)   # noqa: E731
        self.assertEqual(stepstore.said_inputs(self.root, parts()), "")
        _write(os.path.join(self.root, "a.fk"), "factory B\n")
        _write(os.path.join(self.root, "out", "force.json"), {"hand": 2})
        said = stepstore.said_inputs(self.root, parts())
        self.assertIn("source (a.fk)", said)
        self.assertIn("hands", said)
        self.assertEqual(stepstore.said_inputs(self.root, parts()), "")


if __name__ == "__main__":
    unittest.main()

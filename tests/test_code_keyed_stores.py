"""SPEC U1: a warm store and an empty one give the same result. The compile store's entries and
the route failure memo are keyed by the toolkit's code, so a stored unit laid by other code is
not taken, whether or not the router's version number was raised."""
import tempfile
import unittest
from unittest import mock

from fkcore import compiled, route, stepstore


class CodeKeyedStoresTest(unittest.TestCase):
    def test_unit_of_other_code_not_taken(self):
        store = compiled.Store(tempfile.mkdtemp())
        with mock.patch.object(stepstore, "_code", "a" * 40):
            self.assertEqual(store.save("Gears", "k1", "ga", {"g": []}), 1)
            self.assertEqual(compiled.Store(store.dir).load("Gears", "k1"), {"g": []})
        with mock.patch.object(stepstore, "_code", "b" * 40):
            self.assertIsNone(compiled.Store(store.dir).load("Gears", "k1"))

    def test_memo_key_holds_the_code(self):
        with mock.patch.object(stepstore, "_code", "a" * 40):
            a = route._code_key()
        with mock.patch.object(stepstore, "_code", "b" * 40):
            self.assertNotEqual(route._code_key(), a)


if __name__ == "__main__":
    unittest.main()

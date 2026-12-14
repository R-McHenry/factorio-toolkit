"""The balancer layouts are read through the data-set boundary (F3; pass 59): a data set that
has its own ``balancers/b2.txt`` is read, one that lacks it takes the base data set's."""
import os
import shutil
import tempfile
import unittest
from unittest import mock

from fk.facts import pack
from fk.router.search import widebal


class BalancersThroughPack(unittest.TestCase):

    def setUp(self):
        self.root = tempfile.mkdtemp()
        widebal._CACHE.clear()
        self.addCleanup(widebal._CACHE.clear)
        self.addCleanup(shutil.rmtree, self.root, True)

    def _with_set(self, files):
        d = os.path.join(self.root, "s", "balancers")
        os.makedirs(d, exist_ok=True)
        for fname, text in files.items():
            with open(os.path.join(d, fname), "w", encoding="utf-8") as fh:
                fh.write(text)
        return mock.patch.dict(os.environ, {"FK_PACK": "s"}), \
            mock.patch.object(pack, "set_dir", lambda n=None: os.path.join(self.root, n)
                              if n else pack.DATA)

    def test_F3_a_data_sets_own_balancer_is_read(self):
        env, sd = self._with_set({"b2.txt": "splitter 0.5 1 E\n"})
        with env, sd:
            self.assertEqual(widebal.template(2), [("splitter", 0.5, 1.0, 1, {})])

    def test_F3_a_balancer_the_set_lacks_is_the_base_sets(self):
        base = widebal.template(4)
        widebal._CACHE.clear()
        env, sd = self._with_set({"b2.txt": "splitter 0.5 1 E\n"})
        with env, sd:
            self.assertIsNotNone(base)
            self.assertEqual(widebal.template(4), base)


if __name__ == "__main__":
    unittest.main()

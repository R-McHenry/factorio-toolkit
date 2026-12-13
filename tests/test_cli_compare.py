"""``fk compare`` against a game folder (X7, K21): a game-only row says whether the folder's
record has it."""
import contextlib
import io
import os
import unittest
from unittest import mock

from fk import cli
from fk.game import record as REC
from fk.geom import Node
from fk.layout import InstRec, Layout, save
from tests import _fake_link as F
from tests.test_game_read import at, CAT


class CliCompareTest(unittest.TestCase):
    def test_X7_K21_the_compare_command_says_whether_the_record_has_a_game_only_entity(self):
        g = F.FakeGame(dump=F.dump(at("wooden-chest", (0, 0)), at("iron-chest", (2, 0)),
                                   at("iron-chest", (4, 0))))
        self.addCleanup(g.cleanup)
        REC.save(REC.Record((REC.Row((2, 0), "iron-chest", "old/i", None, "old", 1),)), g.folder)
        path = os.path.join(g.folder, "base.fkp")
        base = Layout(name="base", node=Node("base"), insts={"a": InstRec("a", "A", 0, 0)})
        save(base.with_entities(add=[base.entity("a/c", "wooden-chest", 0, 0, None, ())]), path,
             CAT)
        seen = {}
        real = cli._print

        def grab(v, *a, **k):
            seen["c"] = v
            return real(v, *a, **k)
        with mock.patch.object(cli, "_game", return_value=g), \
                mock.patch.object(cli, "_print", grab), \
                contextlib.redirect_stdout(io.StringIO()):
            cli.main(["compare", path, "@0,0", "--area", "0,0,6,2", "--folder", g.folder])
        self.assertEqual({d.cell: d.recorded for d in seen["c"].game_only},
                         {(2, 0): True, (4, 0): False})


if __name__ == "__main__":
    unittest.main()

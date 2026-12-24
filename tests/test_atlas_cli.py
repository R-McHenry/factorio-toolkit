"""``fk atlas``: what it takes, told apart by what each file holds (V16), and its words."""
import contextlib
import io
import os
import tempfile
import unittest

from fk import cli
from fk.atlas.call import place_of
from fk.atlas.inputs import sort
from fk.report import Misuse
from tests import _atlaskit as K


class Words(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls._tmp.cleanup)
        cls.dir = K.base(cls._tmp.name)
        cls.at("p.plan", "from start\n[\n  one: paste out/one.fkp @0,0 ghosts\n]\nend 2m\n")
        cls.at("g.txt", "terrain 1 nauvis 0,0,9,9\nblocked water 0,5+3\n")
        cls.at("m.json", '{"measured": "one", "rows": []}')

    @classmethod
    def at(cls, name, text=None):
        path = os.path.join(cls.dir, *name.split("/"))
        return path if text is None else K.write(path, text)

    def fk(self, *words):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(["atlas", *words])
        return code, out.getvalue()

    def test_V16_each_kind_is_taken_for_what_it_holds_in_any_order(self):
        names = ["out", "game", "p.plan", "g.txt", "m.json"]
        for some in (names, names[::-1]):
            i = sort([self.at(n) for n in some])
            self.assertEqual(
                (i.folders, i.record, i.play, i.plan, i.grounds, i.measured),
                ([self.at("out")], self.at("game/record.jsonl"), self.at("game/plays/p.jsonl"),
                 self.at("p.plan"), [self.at("g.txt")], [self.at("m.json")]))

    def test_V16_a_source_brings_its_layout_and_a_play_its_plan(self):
        i = sort([self.at("game/plays/p.jsonl"), self.at("out/one.fkp")])
        self.assertEqual((i.play, i.plan), (self.at("game/plays/p.jsonl"), self.at("p.plan")))

    def test_V16_what_is_none_of_them_is_a_misuse_that_lists_them(self):
        self.at("x.txt", "a letter\n")
        for name in ("x.txt", "nothing.fkp"):
            with self.assertRaises(Misuse) as got:
                sort([self.at(name)])
            self.assertIn("a terrain file", str(got.exception))

    def test_V10_a_bundle_goes_beside_its_inputs(self):
        self.assertEqual(place_of(sort([self.at("out/one.fkp")])), self.at("out/atlas/one"))
        self.assertEqual(place_of(sort([self.at("out"), self.at("game")])), self.at("game/atlas"))

    def test_V10_write_writes_it_whole_and_serves_nothing(self):
        code, text = self.fk(self.at("out/one.fkp"), self.at("g.txt"), "--write", "-o", self.at("w"))
        self.assertEqual(code, cli.OK, text)
        self.assertIn("atlas w: 5 entities on nauvis, 1 block\n", text)
        man = K.doc(self.dir, "manifest.json", out="w")
        self.assertEqual((man["blocks"][0]["state"], man["surfaces"][0]["ground"]),
                         ("ready", "ground/nauvis.json"))

    def test_V10_a_folder_of_other_files_is_never_written_into(self):
        code, text = self.fk(self.at("out/one.fkp"), "--write", "-o", self.at("game"))
        self.assertEqual(code, cli.MISUSE)
        self.assertIn("holds other files", text)


if __name__ == "__main__":
    unittest.main()

"""``fk draw``: a layout as a plan (V10). Pure: no game."""
import os
import tempfile
import unittest
import xml.dom.minidom

from fk import cli
from fk.api import draw, read_layout
from fk.design.elaborate import elaborate
from fk.facts.catalog import Catalog
from fk.layout import text
from fk.rail.lay import lay_tracks
from fk.report import Misuse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAT = Catalog.load()


def corpus(name):
    return os.path.join(ROOT, "corpus", name, "layout.fkp")


class Plans(unittest.TestCase):
    def test_V10_every_entity_is_drawn_once_with_its_key(self):
        lay = read_layout(corpus("sushi-red"))
        got = draw(lay)
        self.assertEqual(got.entities, len(lay.entities))
        doc = xml.dom.minidom.parseString(got.svg)
        keys = [t.firstChild.data.split("  ")[0] for t in doc.getElementsByTagName("title")]
        self.assertEqual(sorted(keys), sorted(lay.entities))
        self.assertIn("science", got.svg)                               # a recipe in words

    def test_V10_a_hand_goes_from_where_it_takes_to_where_it_drops(self):
        lay = text.loads("fkp 3 t\ninst a module origin 0,0 rot 0\ne a/1 inserter 5,5 E\ne a/2 long-handed-inserter 5,9 N\n")
        svg = draw(lay).svg
        self.assertIn("M6.22 5.5L4.98 5.5", svg)                         # it faces the side it takes from
        self.assertIn("M5.5 8.06L5.5 10.74", svg)

    def test_V10_a_box_shows_its_cells_alone(self):
        lay = read_layout(corpus("sushi-red"))
        got = draw(lay, box=(0, 0, 5, 5))
        self.assertLess(got.entities, len(lay.entities))
        self.assertIn('viewBox="0 0 6 6"', got.svg)
        with self.assertRaises(Misuse):
            draw(lay.with_entities(remove=list(lay.entities)))

    def test_V10_rails_by_their_blocks(self):
        d = elaborate(os.path.join(ROOT, "examples", "rails", "network.fk"))
        lay = lay_tracks(d, d.layout).layout
        plain, blocks = draw(lay), draw(lay, blocks=True)
        rails = sum(CAT.is_rail(e.name) for e in lay.entities.values())
        self.assertEqual((plain.svg.count('class="r"'), blocks.svg.count('class="r"')), (rails, rails))
        hues = lambda svg: {p.split('"')[0] for p in svg.split(' stroke="')[1:] if 'class="r"' in p[:20]}     # noqa: E731
        self.assertEqual(len(hues(plain.svg)), 1)
        self.assertGreater(len(hues(blocks.svg)), 5)
        for name in ("North", "East", "South", ">rn<"):
            self.assertIn(name, plain.svg)

    def test_V10_the_command_writes_the_file(self):
        with tempfile.TemporaryDirectory() as t:
            out = os.path.join(t, "x", "p.svg")
            self.assertEqual(cli.main(["draw", corpus("sushi-red"), "-o", out, "--no-modules"]), 0)
            with open(out, encoding="utf-8") as f:
                self.assertTrue(f.read().startswith("<svg"))


if __name__ == "__main__":
    unittest.main()

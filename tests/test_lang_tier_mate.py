"""A Literal file names the underground and the splitter of its belt's tier (M36, M27, F2):
``$belt.underground`` is the underground that runs at ``$belt``'s speed, read from the game's
data."""
import os
import tempfile
import unittest

from fk.design import elaborate
from fk.design import literal as litmod
from fk.facts.catalog import Catalog, TIER_MATES
from fk.geom import Node

_CAT = []


def cat():
    if not _CAT:
        _CAT.append(Catalog.load())
    return _CAT[0]


def read(text, params):
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "x.ent")
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        return litmod.read(p, params, Node("t"), cat())


class TierMateFacts(unittest.TestCase):
    """M36, F2: the mate is the entity of the wanted type at the same belt speed."""

    def test_M36_every_tier_of_the_game_has_one_underground_and_one_splitter(self):
        """M36: each transport belt of the catalog has exactly one underground and one splitter at its speed."""
        c = cat()
        belts = [n for n, r in c._entities.items() if r.get("type") == "transport-belt"]
        self.assertGreaterEqual(len(belts), 3)
        for b in belts:
            u, s = c.tier_mate(b, "underground"), c.tier_mate(b, "splitter")
            self.assertEqual(c.kind(u), "underground-belt")
            self.assertEqual(c.kind(s), "splitter")
            speed = c.entity(b)["belt_speed"]
            self.assertEqual((c.entity(u)["belt_speed"], c.entity(s)["belt_speed"]), (speed, speed))
            self.assertEqual(c.tier_mate(u, "belt"), b)        # and back again
            self.assertEqual(c.tier_mate(s, "underground"), u)

    def test_M36_named_tiers(self):
        """M36: the vanilla names come out of the speeds, not out of the names."""
        c = cat()
        self.assertEqual(c.tier_mate("transport-belt", "underground"), "underground-belt")
        self.assertEqual(c.tier_mate("fast-transport-belt", "underground"), "fast-underground-belt")
        self.assertEqual(c.tier_mate("express-transport-belt", "splitter"), "express-splitter")
        self.assertEqual(c.tier_mate("express-underground-belt", "underground"),
                         "express-underground-belt")

    def test_M36_M35_quality_is_kept(self):
        """M36, M35: a belt at a quality gives its mate at the same quality."""
        self.assertEqual(cat().tier_mate("fast-transport-belt@rare", "underground"),
                         "fast-underground-belt@rare")

    def test_M36_refusals(self):
        """M36: an unknown word, an entity with no belt speed, or an unknown entity is refused."""
        c = cat()
        with self.assertRaises(ValueError):
            c.tier_mate("transport-belt", "loader2")
        with self.assertRaises(ValueError):
            c.tier_mate("assembling-machine-2", "underground")
        with self.assertRaises(KeyError):
            c.tier_mate("no-such-belt", "underground")
        self.assertEqual(sorted(TIER_MATES), ["belt", "splitter", "underground"])

    def test_M36_a_speed_with_two_mates_is_refused(self):
        """M36: where two entities of the type share the speed (a mod), neither is picked."""
        c = Catalog.from_dict({"entities": [
            {"name": "b", "type": "transport-belt", "belt_speed": 0.5},
            {"name": "u1", "type": "underground-belt", "belt_speed": 0.5},
            {"name": "u2", "type": "underground-belt", "belt_speed": 0.5}], "recipes": []})
        with self.assertRaises(ValueError) as cm:
            c.tier_mate("b", "underground")
        self.assertIn("u1, u2", str(cm.exception))
        with self.assertRaises(ValueError):
            c.tier_mate("b", "splitter")                         # none at that speed


class TierMateInALiteral(unittest.TestCase):
    """M36, M27: `$name.MATE` in a Literal file."""

    def test_M36_literal_file_puts_in_the_mates(self):
        """M36: $belt, $belt.underground and $belt.splitter follow one parameter."""
        rows, found = read("$belt 0,0 N\n$belt.underground 0,1 N ug=in\n"
                           "$belt.splitter 1,3 N\n", {"belt": "fast-transport-belt"})
        self.assertEqual(found, [])
        self.assertEqual([e.name for _, e in rows],
                         ["fast-transport-belt", "fast-underground-belt", "fast-splitter"])

    def test_M36_a_bad_mate_is_a_finding_and_reads_nothing(self):
        """M36, M4: an unknown word or a non-belt names the forms to write instead."""
        rows, found = read("$belt.loader2 0,0 N\n", {"belt": "fast-transport-belt"})
        self.assertEqual((rows, found[0].code), ([], "tier-mate"))
        self.assertIn("$belt.underground", found[0].advice)
        rows, found = read("$m.underground 0,0 N\n", {"m": "assembling-machine-2"})
        self.assertEqual((rows, found[0].code), ([], "tier-mate"))
        rows, found = read("$belt.underground 0,0 N\n", {})
        self.assertEqual((rows, found[0].code), ([], "unset-param"))

    def test_M36_a_period_after_a_name_is_still_text(self):
        """M27: `$name.` followed by no word is the name and a period, as before."""
        rows, found = read("# $belt. comes from the Literal\n$belt 0,0 N\n",
                           {"belt": "transport-belt"})
        self.assertEqual((found, [e.name for _, e in rows]), ([], ["transport-belt"]))

    def test_M36_one_belt_parameter_sets_the_cell_tier(self):
        """M36, M8: a module with one `belt` parameter places its underground at the belt's tier."""
        ent = ("$belt 0,2 N\n$belt.underground 0,1 N ug=in\n"
               "$belt.underground 0,-2 N ug=out\n")
        src = ('module Cell<belt = express-transport-belt> box (0, -2) (0, 2) {\n'
               '  c = Literal<file="cell.ent", belt=$belt> @(0, 0)\n'
               '}\n'
               'a = Cell @(0, 0)\n'
               'b = Cell<belt=fast-transport-belt> @(4, 0)\n')
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "cell.ent"), "w", encoding="utf-8") as f:
                f.write(ent)
            p = os.path.join(d, "t.fk")
            with open(p, "w", encoding="utf-8") as f:
                f.write(src)
            des = elaborate(p, None, catalog=cat())
        self.assertEqual([f.code for f in des.findings if not f.warning], [])
        names = {k: e.name for k, e in des.layout.entities.items()}
        self.assertEqual(sorted(n for k, n in names.items() if k.startswith("a/")),
                         ["express-transport-belt", "express-underground-belt",
                          "express-underground-belt"])
        self.assertEqual(sorted(n for k, n in names.items() if k.startswith("b/")),
                         ["fast-transport-belt", "fast-underground-belt", "fast-underground-belt"])


if __name__ == "__main__":
    unittest.main()

"""exp10 finding 16: a JSON Literal entity's ``control_behavior`` was dropped without a
word, and ``set LIT.NAME: cb.X=...`` on a Literal's named machine was refused ("set names hands
NAME.out or NAME.in"); only a whole-instance ``set LIT: cb.X=...`` worked."""
import base64
import json
import os
import shutil
import tempfile
import unittest
import zlib

from fkcore import circuits, codec, expand, fkp, lang, route
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()

LIT = {"entities": [
    {"name": "assembling-machine-2", "x": 1.5, "y": 1.5, "recipe": "iron-gear-wheel",
     "control_behavior": {"circuit_set_recipe": True}},
    {"name": "assembling-machine-2", "x": 5.5, "y": 1.5, "recipe": "iron-gear-wheel"}],
    "names": {"a": 0, "b": 1}}


class LiteralControlBehaviourTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fklitcb-")
        self.addCleanup(lambda: shutil.rmtree(self.dir, ignore_errors=True))

    def flat(self, extra="", lit=LIT):
        with open(os.path.join(self.dir, "am.json"), "w", encoding="utf-8") as fh:
            json.dump(lit, fh)
        f = lang.parse('am = Literal<file="am.json"> @(0, 0)\n' + extra,
                       os.path.join(self.dir, "t.fk"))
        return elaborate(f, dict(f.modules), CAT, "t")

    def laid(self, extra="", lit=LIT):
        flat = self.flat(extra, lit)
        lay, _notes = expand.expand_factory(flat, CAT)
        r = route.route_layout(flat, lay, CAT)
        out, _lines, cks = circuits.lay(flat, r.layout, CAT)
        return flat, out, cks

    @staticmethod
    def blueprint_cb(lay):
        text = codec.blueprint(codec.rows_of(lay))
        doc = json.loads(zlib.decompress(base64.b64decode(text[1:])))
        return {e["tags"]["src"]: e.get("control_behavior")
                for e in doc["blueprint"]["entities"]}

    def test_a_listed_control_behaviour_is_kept_in_the_fkp_and_the_blueprint(self):
        _flat, lay, _cks = self.laid()
        a = "am/assembling-machine-20"
        self.assertEqual(json.loads(lay.entities[a].attrs["cb"]), {"circuit_set_recipe": True})
        back = fkp.loads(fkp.dumps(lay, CAT), "t.fkp")
        self.assertEqual(back.entities[a].attrs, lay.entities[a].attrs)
        self.assertEqual(self.blueprint_cb(lay)[a], {"circuit_set_recipe": True})

    def test_set_on_a_named_machine_lands_on_that_entity(self):
        _flat, lay, cks = self.laid("set am.b: cb.circuit_set_recipe=true\n")
        self.assertEqual(cks, [])
        self.assertEqual(self.blueprint_cb(lay)["am/assembling-machine-21"],
                         {"circuit_set_recipe": True})
        # changed in the source, the next build lays the new value (not "set twice")
        again, _l, cks = circuits.lay(self.flat("set am.b: cb.circuit_set_recipe=false\n"), lay,
                                      CAT)
        self.assertEqual(cks, [])
        self.assertEqual(json.loads(again.entities["am/assembling-machine-21"].attrs["cb"]),
                         {"circuit_set_recipe": False})

    def test_a_key_the_literal_cannot_carry_is_a_check_line(self):
        lit = {"entities": [dict(LIT["entities"][0], tags={"mine": 1})]}
        flat = self.flat(lit=lit)
        got = [c for c in flat.checks if c.code == "literal-dropped"]
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0].where, "am/assembling-machine-20")
        self.assertIn("tags", got[0].msg)


if __name__ == "__main__":
    unittest.main()

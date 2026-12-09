"""5.0.11 (exp10 findings 17 and 18): a pasted layout's wires come with the build, and a raw
setting the entity's type doesn't have is named.

17: ``fk sim paste`` of a .fkp read its rows and dropped its ``w`` records, so the blueprint had
no circuit wires and the wire pass had none to lay; robots built the auto mall's combinators with
every connector empty. Now the records ride into the paste's design: the blueprint carries the
wires between pasted rows (a ghost keeps them when robots build it, measured on 2.1.27), and the
wire pass lays the rest on ghosts or says how many wait.
18: ``set X: cb.FIELD=...`` on a field the entity's control behaviour lacks went in without a word.
"""
import base64
import json
import os
import tempfile
import unittest
import zlib

from fkcore import apply as applymod, codec, fkp, placements, wires
from fkcore.catalog import Catalog
from fkcore.sim import Sim

CAT = Catalog.load()

MALL = """\
fkp 1 factory mall
size 8x4
e am_n/m0 decider-combinator 0.5,1
e am_p/m0 arithmetic-combinator 2.5,1
e am_t/m0 wooden-chest 4.5,0.5
e rp/m0 wooden-chest 6.5,0.5
wire am_net green
wire am_sum red
w am_net green am_n/m0.in rp/m0
w am_sum red am_n/m0.out am_p/m0.in
w am_sum red am_n/m0.out am_t/m0
"""


def bp_wires(text):
    doc = json.loads(zlib.decompress(base64.b64decode(text[1:])).decode("utf-8"))["blueprint"]
    ents = {e["entity_number"]: e["tags"]["src"] for e in doc["entities"]}
    return sorted((ents[a], ca, ents[b], cb) for a, ca, b, cb in doc.get("wires") or ())


class PastedLayoutWires(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "g5.fkp")
        with open(self.path, "w", encoding="utf-8") as fh:
            fh.write(MALL)

    def rows(self):
        got, w = Sim._rows(None, self.path, CAT)
        pid = "base"
        rows = [dict(r, src=f"{pid}/{r['src']}") for r in got]
        return rows, w

    def test_a_sim_paste_reads_the_layout_s_wires(self):
        _rows, w = self.rows()
        self.assertEqual(len(w), 3)

    def test_the_paste_s_blueprint_carries_them(self):
        rows, w = self.rows()
        ps = placements.paste_surface("nauvis", "base", rows, CAT, w)
        prow = applymod.scope_rows(ps)
        got = bp_wires(applymod.paste_blueprint(prow, ps, CAT))
        head = "nauvis:paste/base/"
        self.assertEqual(got, sorted([
            (head + "am_n/m0", 2, head + "rp/m0", 2),      # green: decider input - chest
            (head + "am_n/m0", 3, head + "am_p/m0", 1),    # red: decider output - arith input
            (head + "am_n/m0", 3, head + "am_t/m0", 1),    # red: decider output - chest
        ]))

    def test_without_them_it_carried_none(self):
        rows, _w = self.rows()
        ps = placements.paste_surface("nauvis", "base", rows, CAT)
        self.assertEqual(bp_wires(applymod.paste_blueprint(applymod.scope_rows(ps), ps, CAT)), [])

    def test_the_wire_pass_wants_them(self):
        rows, w = self.rows()
        ps = placements.paste_surface("nauvis", "base", rows, CAT, w)
        prow = applymod.scope_rows(ps)
        self.assertEqual(len(wires.design_wires(prow, ps, CAT, [])), 3)


class WirePassOnGhosts(unittest.TestCase):
    def test_a_ghost_end_is_read_and_never_cut(self):
        data = {"w": [["wooden-chest", 1.5, 0.5, 1, "inserter", 2.5, 0.5, 1, 1],
                      ["wooden-chest", 1.5, 0.5, 2, "inserter", 2.5, 0.5, 2, 0],
                      ["wooden-chest", 1.5, 0.5, 2, "inserter", 2.5, 0.5, 2]]}
        ghosts = set()
        have = wires.world_wires(data, ghosts)
        self.assertEqual(len(have), 2)
        self.assertEqual([w[0][3] for w in ghosts], [1])

    def test_the_line_says_what_waits_and_what_went_on_ghosts(self):
        rep = wires.Pass(added=3, ghosts=2, waiting=1)
        line = rep.line()
        self.assertIn("3 added (2 on ghosts: robots build them wired)", line)
        self.assertIn("1 wait for an end that is not in the game yet", line)
        self.assertIn("fk wait built", line)
        self.assertEqual(wires.Pass(waiting=2).line().split(",")[0], "wires: 0 added")
        self.assertIsNone(wires.Pass().line())

    def test_an_add_may_take_a_ghost_and_a_cut_may_not(self):
        lua = wires.lua_edit("nauvis", [["add", "wooden-chest", 1.5, 0.5, 1, "inserter", 2.5,
                                         0.5, 1]])
        self.assertIn("ghost_name = n", lua)
        self.assertIn("find(o[2], o[3], o[4], add)", lua)


class RawFieldCheck(unittest.TestCase):
    def test_a_field_the_type_has_is_quiet(self):
        self.assertIsNone(codec.unknown_raw_field("roboport", "cb", "read_items_mode"))
        self.assertIsNone(codec.unknown_raw_field("roboport", "cb", "read_robot_stats"))
        self.assertIsNone(codec.unknown_raw_field("display-panel", "bp", "text"))

    def test_a_field_it_lacks_is_named_with_the_ones_it_has(self):
        got = codec.unknown_raw_field("roboport", "cb", "read_logistics_please")
        self.assertIn("cb.read_logistics_please", got)
        self.assertIn("roboport", got)
        self.assertIn("read_items_mode", got)
        self.assertIn("read_robot_stats", got)

    def test_no_control_behaviour_at_all(self):
        got = codec.unknown_raw_field("small-electric-pole", "cb", "x")
        self.assertIn("no control behaviour", got)

    def test_an_unknown_entity_is_not_judged(self):
        self.assertIsNone(codec.unknown_raw_field("no-such-entity", "cb", "x"))

    def test_the_data_is_the_game_s(self):
        doc = codec.blueprint_fields()
        self.assertTrue(doc.get("version"))
        self.assertIn("read_items_mode", doc["live"]["roboport"])


if __name__ == "__main__":
    unittest.main()

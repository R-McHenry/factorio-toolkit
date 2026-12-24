"""The atlas's bundle of a whole base, and what is kept between two writings of it (V10, V12-V17,
O5), on the tiny base of ``_atlaskit``. No game."""
import json
import os
import tempfile
import unittest
from types import SimpleNamespace

from fk import api
from fk.atlas.bundle import Bundle
from fk.atlas.inputs import sort, write_measured
from fk.game.reading import Reading, Seen, dump
from tests import _atlaskit as K


class Base(unittest.TestCase):
    """One base for all of them, read and never changed."""

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls._tmp.cleanup)
        cls.dir = K.base(cls._tmp.name)
        cls.b = K.made(cls.dir, "out", "game")
        cls.man = K.doc(cls.dir, "manifest.json")
        cls.blocks = {b["id"]: b for b in cls.man["blocks"]}
        cls.map = K.doc(cls.dir, "map", "nauvis.json")

    def rows(self, block):
        m = self.map
        return [i for i in range(m["n"]) if m["dict"]["blocks"][m["block"][i]] == block]

    def test_V10_every_file_named_is_there_and_every_part_that_is_not_says_why(self):
        for b in self.man["blocks"]:
            for part in ("design", "rates", "lanes", "cover"):
                self.assertTrue(os.path.isfile(os.path.join(self.dir, "b", b[part])))
        missing = {m["part"]: m for m in self.man["missing"]}
        self.assertEqual(set(missing), {"ground", "live", "plan"})
        self.assertTrue(all(m["why"] and m["how"] for m in missing.values()))

    def test_V13_each_piece_is_of_the_paste_that_put_it_there(self):
        self.assertEqual(set(self.blocks), {"one", "two"})
        m = self.map
        for name, (x, y) in K.PLACES.items():
            mine = self.rows(name)
            want = K.pieces(os.path.join(self.dir, "out", f"{name}.fkp"), (x, y))
            self.assertEqual(sorted((m["key"][i], *m["at"][2 * i:2 * i + 2]) for i in mine),
                             sorted((k, X, Y) for k, _n, X, Y, _net in want))
            self.assertEqual({m["built"][i] - m["tick"][i] for i in mine}, {60})

    def test_V13_a_piece_a_later_paste_replaced_is_listed_apart(self):
        names = [n["name"] for n in self.map["dict"]["names"]]
        self.assertNotIn("stone-wall", names)
        past = K.doc(self.dir, "past", "nauvis.json")
        self.assertEqual((past["n"], past["at"], past["gone"]), (1, [0, 10], [200]))

    def test_V14_L6_a_layout_is_judged_with_the_parameters_its_line_names(self):
        self.assertEqual(self.blocks["two"]["params"], {"far": 6, "item": "copper-plate"})
        rates = K.doc(self.dir, self.blocks["two"]["rates"])
        design = K.doc(self.dir, self.blocks["two"]["design"])
        self.assertIn([["copper-plate"]], [p["items"] for p in design["ports"]])
        self.assertTrue(rates["complete"])

    def test_V10_the_play_is_columns_on_one_axis(self):
        p = K.doc(self.dir, "play.json")
        self.assertEqual((p["tick"], p["made"], p["ended"]),
                         ([3600, 7200], {"iron-plate": [60, 120]}, 7200))
        self.assertEqual(p["alerts"], {"no-power": [2, 2]})
        self.assertEqual([a["by"] for a in p["actions"]], ["one", "two"])


    def test_V13_with_no_record_the_play_says_what_stands(self):
        K.made(self.dir, "out", "game/plays/p.jsonl", out="p")
        m = K.doc(self.dir, "map", "nauvis.json", out="p")
        self.assertEqual({k: v for k, v in m.items() if k != "past"}, self.map)

    def test_V13_a_paste_of_an_earlier_play_is_found_there(self):
        """The paste ``a`` put out/one.fkp there; the play that runs went on from a save."""
        game, new = os.path.join(self.dir, "game"), os.path.join(self.dir, "later")

        def read(*names):
            with open(os.path.join(game, *names), encoding="utf-8") as f:
                return [json.loads(line.replace('"by": "one"', '"by": "a"')) for line in f]
        play = read("plays", "p.jsonl")
        K.lines(os.path.join(new, "record.jsonl"), read("record.jsonl"))
        K.lines(os.path.join(new, "plays", "p.jsonl"), play)
        K.lines(os.path.join(new, "plays", "q.jsonl"), [r for r in play if r["row"] != "action"])
        b = K.made(self.dir, "out", "later", "later/plays/q.jsonl", out="q")
        got = {r["file"]: r["verdict"] for r in b.man["blocks"]}
        self.assertEqual({os.path.basename(f) for f in got}, {"one.fkp", "two.fkp"})
        self.assertTrue(all(got.values()), got)

    def test_V13_versions_of_one_spot_have_a_map_each(self):
        """``one`` and ``two`` both start at 0,0; neither says where it is pasted."""
        b = K.made(self.dir, "out", out="v")
        self.assertEqual({s["name"]: s["entities"] for s in b.man["surfaces"]}, {"nauvis": 5, "two": 5})
        self.assertEqual([r["surface"] for r in b.man["blocks"]], ["nauvis", "two"])


def open_lines(path):
    with open(path, encoding="utf-8") as f:
        return f.read().splitlines()


class Kept(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = K.base(tmp.name)

    def open(self, *paths):
        b = Bundle(os.path.join(self.dir, "b"), sort([os.path.join(self.dir, p) for p in paths]),
                   workers=1)
        self.addCleanup(b.close)
        b.refresh()
        self.assertTrue(b.wait(120))
        return b

    def test_V12_V19_only_what_an_input_changes_is_written_again(self):
        b = self.open("out", "game")
        b.out.took()
        self.assertFalse(b.stale())
        b.refresh()
        self.assertEqual(b.out.took(), ([], []))
        K.compile_to(self.dir, "two", {"item": "stone", "far": 6})
        self.assertTrue(b.stale())
        b.refresh()
        self.assertTrue(b.wait(120))
        changed, gone = b.out.took()
        self.assertEqual({f.split("/")[1] for f in changed if f.startswith("blocks/")}, {"two"})
        self.assertNotIn("play.json", changed)
        self.assertEqual(gone, [])

    def test_V15_a_result_is_used_again_until_its_source_changes(self):
        self.open("out").close()
        b = Bundle(os.path.join(self.dir, "b"), sort([os.path.join(self.dir, "out")]), workers=1)
        self.addCleanup(b.close)
        b.refresh()
        self.assertEqual(b.progress()["waiting"], 0)
        with open(os.path.join(self.dir, "cell.fk"), "a", encoding="utf-8") as f:
            f.write("# a word more\n")
        b.refresh()
        self.assertEqual(b.progress()["waiting"], 2)

    def test_V15_layouts_of_one_design_are_judged_as_one(self):
        """Its chests in one file, the net's carriers in the other."""
        with open(os.path.join(self.dir, "out", "one.fkp"), encoding="utf-8") as f:
            text = f.readlines()
        for name, other in (("one", "e ~"), ("rest", ("e a", "e b"))):
            K.write(os.path.join(self.dir, "out", f"{name}.fkp"),
                    "".join(t for t in text if not t.startswith(other)))
        os.remove(os.path.join(self.dir, "out", "two.fkp"))
        b = self.open("out")
        rows = {r["id"]: r for r in b.man["blocks"]}
        self.assertEqual((rows["one"]["with"], rows["rest"]["with"]), (["rest"], ["one"]))
        self.assertEqual(rows["one"]["verdict"], "verdict: complete")
        self.assertEqual(rows["one"]["rates"], rows["rest"]["rates"])
        self.assertEqual(os.listdir(os.path.join(self.dir, "b", "blocks")), ["one"])

    def without(self, name, start, to=None):
        """``out/NAME.fkp`` with no entity line that starts so, written to ``out/TO.fkp``."""
        path = os.path.join(self.dir, "out", f"{name}.fkp")
        with open(path, encoding="utf-8") as f:
            text = f.readlines()
        self.assertTrue(any(t.startswith(start) for t in text))
        K.write(os.path.join(self.dir, "out", f"{to or name}.fkp"),
                "".join(t for t in text if not t.startswith(start)))

    def test_V11_a_piece_a_script_took_out_of_the_layout_is_left_out(self):
        """A drill of two: the design's port on it points at it, and the verdict is short by it."""
        K.write(os.path.join(self.dir, "mine.fk"), K.MINE)
        K.compile_to(self.dir, "whole", source="mine.fk")
        self.without("whole", "e d2/", to="mine")
        b = self.open("out/mine.fkp")
        row, = b.man["blocks"]
        d = K.doc(self.dir, row["design"])
        self.assertEqual(d["left_out"], [{"key": "d2/m/m", "name": "electric-mining-drill",
                                          "at": [6, 0], "box": [5, -1, 7, 1], "d": -1}])
        ports = {p["path"]: (p["machine"] >= 0, p.get("left_out")) for p in d["ports"]}
        self.assertEqual((ports["d1.out"], ports["d2.out"]), ((True, None), (False, 0)))
        self.assertEqual(row["left_out"], 1)
        self.assertIn("short", row["verdict"])

    def test_V11_a_piece_that_is_elsewhere_says_where_and_is_not_counted(self):
        """The chest ``two`` lacks stands on the map; the drill is in a layout not pasted here."""
        self.without("two", "e b/")
        K.write(os.path.join(self.dir, "mine.fk"), K.MINE)
        K.compile_to(self.dir, "whole", source="mine.fk")
        self.without("whole", "e d2/", to="mine")
        K.lines(os.path.join(self.dir, "game", "record.jsonl"), [
            *(json.loads(t) for t in open_lines(os.path.join(self.dir, "game", "record.jsonl"))),
            *({"by": "mine", "cell": [x, y + 40], "key": k, "name": n, "net": net, "tick": 300,
               "surface": "nauvis"}
              for k, n, x, y, net in K.pieces(os.path.join(self.dir, "out", "mine.fkp"), (0, 0)))])
        b = self.open("out", "game")
        got = {}
        for r in b.man["blocks"]:
            e = K.doc(self.dir, r["design"])["left_out"]
            got[r["id"]] = (r.get("left_out"), [{k: v for k, v in x.items() if k in ("row", "layout")}
                                                for x in e])
        m = K.doc(self.dir, "map", "nauvis.json")
        there = next(i for i in range(m["n"]) if m["at"][2 * i:2 * i + 2] == [6, 10])
        self.assertEqual(got["two"], (None, [{"row": there}]))
        self.assertEqual(got["mine"][0], None)
        self.assertTrue(got["mine"][1][0]["layout"].endswith("out/whole.fkp"))

    def test_V14_a_source_that_gives_another_design_is_not_used(self):
        """No line of its own (an older layout), and defaults that are not what it was made with."""
        path = os.path.join(self.dir, "out", "two.fkp")
        with open(path, encoding="utf-8") as f:
            text = [t for t in f if not t.startswith("# from")]
        K.write(path, "".join(text))
        b = self.open("out/two.fkp")
        row, = b.man["blocks"]
        self.assertEqual((row["state"], row["rates"]), ("none", None))
        self.assertIn("cell.fk read with its defaults gives another design", row["why"])
        self.assertIn("rates", [m["part"] for m in b.man["missing"]])

    def test_V17_a_readings_states_go_to_the_rows_by_cell_and_name(self):
        layout = api.read_layout(os.path.join(self.dir, "out", "one.fkp"))
        here = {layout.xy(e): k for k, e in layout.entities.items()}
        seen = {here[0, 0]: Seen(doing="full", holds=(("chest", "iron-plate", 7),)),
                here[8, 0]: Seen(state="ghost")}
        for name, out in (("game", "b"), (None, "alone")):
            r = Reading((0, 0, 9, 1), 9000, "nauvis", layout, seen)
            dump(r, os.path.join(self.dir, "r.json"))
            b = K.made(self.dir, *(["out", name] if name else []), "r.json", out=out)
            live = K.doc(self.dir, b.man["live"][0]["file"], out=out)
            m = K.doc(self.dir, "map", "nauvis.json", out=out)
            row = {tuple(m["at"][2 * i:2 * i + 2]): i for i in range(m["n"])}
            words = live["dict"]
            self.assertEqual(words["doing"][live["doing"][row[0, 0]]], "full")
            self.assertEqual(words["state"][live["state"][row[8, 0]]], "ghost")
            p, i, n = live["holds"][str(row[0, 0])]
            self.assertEqual((words["place"][p], words["items"][i], n), ("chest", "iron-plate", 7))

    def test_O5_V11_measured_rates_go_to_their_own_layouts_connections(self):
        m = SimpleNamespace(ticks=60, game_version="2.1.27", rows=[
            SimpleNamespace(net="n", port="b.fill", role="consumer", asked=0.5, got=0.4)])
        write_measured(m, "out/one.fkp", os.path.join(self.dir, "m.json"))
        K.made(self.dir, "out", "m.json")
        got = {n: [c["measured"] for c in K.doc(self.dir, "blocks", n, "rates.json")["connections"]
                   if c["role"] == "consumer"] for n in ("one", "two")}
        self.assertEqual(got, {"one": [0.4], "two": [None]})

    def test_V10_a_script_gives_the_design_it_holds(self):
        """The design is one the script changed: no file says it, and none is read for it."""
        api.force(research="none")
        d = api.elaborate(os.path.join(self.dir, "cell.fk"))
        t = api.asks(d)
        layout = api.route(d, api.standing_layout(d), t).layout
        os.remove(os.path.join(self.dir, "cell.fk"))
        a = api.atlas(design=d, layout=layout, table=t, out=os.path.join(self.dir, "s"))
        self.assertEqual([b["verdict"] for b in a.blocks], ["verdict: complete"])
        self.assertTrue(a.size > 0 and a.lines)


if __name__ == "__main__":
    unittest.main()

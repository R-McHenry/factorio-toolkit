"""G1: the toolkit works in whole-number cells only. A sweep that no layout, finding or printed
position holds a fraction.

Over: every stored corpus layout (``corpus/*/layout.fkp``) and every ``.fkp`` the story keeps
(``story/out``, if present; another worker may be writing it, so a file that does not read is
skipped and named, not failed); the router's output for a few small designs (a plain belt, a
``balance lane`` balancer placed from a facts file of half-cell centres, a fluid net, two nets
with long hands); the judge's findings on those and on a route cut in two; every report line
of those results; the stored source (``.fk``, ``.ent``) of the corpus, the story and the library.

What is looked at in a layout: each entity's origin cell, direction and covered cells; each
instance's origin, turn and area; the layout's box; each inserter's pickup and drop cells and its
``pick``/``drop`` vectors; and every number pair written in the canonical text. In text, a
position is a pair ``X,Y`` (G5, G23); a pair with a decimal point in it is a fraction.
"""
import glob
import os
import re
import unittest

from tests._judgekit import asks, cat, design, judge, route

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: a number pair with a fraction in either half: 1.5,2  3,-0.5  (2.5, 3)
FRACTION_PAIR = re.compile(
    r"(?<![\w.])\(?\s*(-?\d+\.\d+\s*,\s*-?\d+(?:\.\d+)?|-?\d+\s*,\s*-?\d+\.\d+)(?![\w.])")


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


def is_whole(v):
    return isinstance(v, int) and not isinstance(v, bool)


def fraction_pairs(text):
    """[(line number, line)] of the lines of ``text`` that hold a number pair with a fraction.
    A comment line (``#``) of a stored file is prose and is read too."""
    return [(n, line.strip()) for n, line in enumerate(text.splitlines(), 1)
            if FRACTION_PAIR.search(line)]


def layout_faults(lay, label):
    """Every place a layout holds a fraction: -> [text]."""
    from fk.facts import arms as armsmod
    from fk.judge import carriers as carriersmod
    from fk.layout import text as fkp_text
    c = cat()
    out = []
    for k, e in lay.entities.items():
        x, y = lay.xy(e)
        d = lay.dir(e)
        if not (is_whole(x) and is_whole(y)):
            out.append(f"{label}: {k} stands at {x!r},{y!r}")
        if d is not None and not (is_whole(d) and 0 <= d < 16):
            out.append(f"{label}: {k} faces {d!r}")
        if c.has_entity(e.name):
            for cx, cy in lay.cells(c, e):
                if not (is_whole(cx) and is_whole(cy)):
                    out.append(f"{label}: {k} covers {cx!r},{cy!r}")
                    break
        for a in ("pick", "drop"):
            v = e.attr(a)
            if v is not None:
                try:
                    vx, vy = armsmod.parse(v)
                except Exception:          # noqa: BLE001 - a malformed vector is a fault too
                    out.append(f"{label}: {k} {a}={v}")
                    continue
                if not (float(vx).is_integer() and float(vy).is_integer()):
                    out.append(f"{label}: {k} {a}={v}")
    for p, i in lay.insts.items():
        if not all(is_whole(v) for v in (i.x, i.y, i.rot)):
            out.append(f"{label}: inst {p} at {i.x!r},{i.y!r} rot {i.rot!r}")
        area = i.area
        if isinstance(area, tuple) and area:
            flat = [v for a in area for v in (a if isinstance(a, tuple) else (a,))]
            if not all(is_whole(v) for v in flat):
                out.append(f"{label}: inst {p} area {area!r}")
    known = {k: e for k, e in lay.entities.items() if c.has_entity(e.name)}
    sub = lay.with_entities(remove=[k for k in lay.entities if k not in known])
    b = sub.box(c)
    if b is not None and not all(is_whole(v) for v in b):
        out.append(f"{label}: box {b!r}")
    g = carriersmod.graph(sub, c)
    for k, n in g.nodes.items():
        if n.kind != "inserter":
            continue
        hand = g.inserter_tiles(k)
        if hand is None:
            continue
        for cell in hand:
            if not all(is_whole(v) for v in cell):
                out.append(f"{label}: {k} picks or drops at {cell!r}")
    for n, line in fraction_pairs(fkp_text.dumps(lay)):
        out.append(f"{label}: text line {n}: {line}")
    return out


def stored_layouts():
    paths = sorted(glob.glob(os.path.join(ROOT, "corpus", "*", "layout.fkp")))
    story = sorted(glob.glob(os.path.join(ROOT, "story", "out", "*.fkp")))
    return paths, story


class StoredLayouts(unittest.TestCase):

    def test_G1_every_corpus_layout_holds_whole_cells_only(self):
        from fk.layout import load
        paths, _story = stored_layouts()
        self.assertGreaterEqual(len(paths), 30)
        faults = []
        for p in paths:
            label = os.path.relpath(p, ROOT)
            with open(p, encoding="utf-8") as f:
                faults += [f"{label}: line {n}: {line}" for n, line in fraction_pairs(f.read())]
            faults += layout_faults(load(p), label)
        self.assertEqual(faults, [], "\n".join(faults[:20]))

    def test_G1_every_stored_story_layout_holds_whole_cells_only(self):
        from fk.layout import load
        _paths, story = stored_layouts()
        if not story:
            self.skipTest("the story keeps no layouts (story/out)")
        faults, unread = [], []
        for p in story:
            label = os.path.relpath(p, ROOT)
            try:
                with open(p, encoding="utf-8") as f:
                    text = f.read()
                lay = load(p)
            except Exception as e:          # noqa: BLE001 - mid-write by the story's worker
                unread.append(f"{label}: {e}")
                continue
            faults += [f"{label}: line {n}: {line}" for n, line in fraction_pairs(text)]
            faults += layout_faults(lay, label)
        self.assertLess(len(unread), len(story), unread)
        self.assertEqual(faults, [], "\n".join(faults[:20]))

    def test_G1_the_story_printed_reports_hold_no_fractional_position(self):
        texts = sorted(glob.glob(os.path.join(ROOT, "story", "out", "*.txt")))
        if not texts:
            self.skipTest("the story keeps no reports (story/out)")
        faults = []
        for p in texts:
            try:
                with open(p, encoding="utf-8") as f:
                    text = f.read()
            except OSError:
                continue
            faults += [f"{os.path.relpath(p, ROOT)}: line {n}: {line}"
                       for n, line in fraction_pairs(text)]
        self.assertEqual(faults, [], "\n".join(faults[:20]))

    def test_G1_stored_source_writes_whole_cells_only(self):
        """The corpus's, the story's and the library's ``.fk`` and ``.ent`` files: no number
        pair with a fraction (positions in source are cells, M13, G3)."""
        pats = ("corpus/*/*.fk", "corpus/*/ents/*.ent", "story/*.fk", "story/ents/*.ent",
                "fk/library/*.fk", "fk/library/ents/*.ent")
        faults, n_files = [], 0
        for pat in pats:
            for p in sorted(glob.glob(os.path.join(ROOT, pat))):
                n_files += 1
                try:
                    with open(p, encoding="utf-8") as f:
                        text = f.read()
                except OSError:
                    continue
                faults += [f"{os.path.relpath(p, ROOT)}: line {n}: {line}"
                           for n, line in fraction_pairs(text)]
        self.assertGreater(n_files, 30)
        self.assertEqual(faults, [], "\n".join(faults[:20]))


# -- router output ---------------------------------------------------------------------------

LONG_HANDS = '''
import Assembler from "machines.fk"
g = Assembler<recipe=iron-gear-wheel> @(2, 5)
tb = Assembler<recipe=transport-belt> @(34, 5)
cu = Src<item=copper-plate> @(8, 8)
k = Assembler<recipe=copper-cable> @(26, 2)
net a_gear: g.take rate=1/s -> tb.feed rate=1/s
net b_cu: cu.take rate=0.5/s -> k.feed rate=0.5/s
'''


def routed_designs():
    """[(label, design, table, route result, judge result)] for a few small designs."""
    from tests.test_promises_n4_balance import PLAIN, PLAIN_NET, go, wide
    out = []
    for label, src in (("one belt", PLAIN_NET), ("balance lane", wide(4, 5, "balance lane")),
                       ("long hands", LONG_HANDS)):
        d, t, r, j = go(src, PLAIN)
        out.append((label, d, t, r, j))
    from tests import test_router_fluid_player as fp
    from fk import force
    force.force("all")
    try:
        d, r, j = fp.compile(fp.TOP, "pipe 4,1\npipe 3,1\n")
        out.append(("fluid", d, asks(d), r, j))
    finally:
        force.force("none")
    return out


_R = []


def routed():
    if not _R:
        _R.extend(routed_designs())
    return _R


def result_text(res):
    """Every line a result prints: its report lines and its findings' text."""
    lines = list(getattr(res, "lines", ()) or ())
    for f in getattr(res, "findings", ()) or ():
        lines.append(f.text())
        lines.append(f.where)
    return lines


class RouterOutput(unittest.TestCase):

    def test_G1_router_layouts_hold_whole_cells_only(self):
        faults = []
        for label, _d, _t, r, _j in routed():
            self.assertTrue(r.layout.entities, label)
            faults += layout_faults(r.layout, label)
        self.assertEqual(faults, [], "\n".join(faults[:20]))

    def test_G1_the_balancer_from_half_cell_centres_stands_on_whole_cells(self):
        """The b2-mix facts file writes centres at x.5; the placed splitters' origins and cells
        are whole and each covers two cells."""
        label, _d, _t, r, _j = [x for x in routed() if x[0] == "balance lane"][0]
        sp = [e for e in r.layout.route_of("plates") if e.name == "splitter"]
        self.assertGreaterEqual(len(sp), 3)
        for e in sp:
            cells = r.layout.cells(cat(), e)
            self.assertEqual(len(cells), 2)
            self.assertTrue(all(is_whole(v) for c in cells for v in c), cells)

    def test_G1_lane_graph_and_inserter_cells_are_whole(self):
        """The judge's carrier graph: every node's origin and tiles, every inserter's pickup and
        drop cell, whole numbers."""
        from fk.judge import carriers as carriersmod
        faults = []
        for label, _d, _t, r, _j in routed():
            g = carriersmod.graph(r.layout, cat())
            for k, n in g.nodes.items():
                cells = [n.cell] + list(n.tiles)
                if n.kind == "inserter" and g.inserter_tiles(k) is not None:
                    cells += list(g.inserter_tiles(k))
                for cell in cells:
                    if not all(is_whole(v) for v in cell):
                        faults.append(f"{label}: {k} {cell!r}")
            for cell in g.at:
                if not all(is_whole(v) for v in cell):
                    faults.append(f"{label}: at {cell!r}")
        self.assertEqual(faults, [], faults[:20])

    def test_G1_route_and_judge_reports_print_no_fractional_position(self):
        faults = []
        for label, _d, _t, r, j in routed():
            for res in (r, j):
                for line in result_text(res):
                    if FRACTION_PAIR.search(line or ""):
                        faults.append(f"{label}: {line}")
        self.assertEqual(faults, [], faults[:20])

    def test_G1_findings_of_a_cut_route_name_whole_cells(self):
        """A belt cut out of the one-belt route: the judge's findings say where, and every cell
        they name (in ``where`` or the text) is whole."""
        label, d, t, r, _j = [x for x in routed() if x[0] == "one belt"][0]
        lay = r.layout
        belts = sorted((e for e in lay.route_of("one") if e.name == "transport-belt"),
                       key=lambda e: lay.xy(e))
        self.assertGreater(len(belts), 3)
        cut = lay.with_entities(remove=[belts[len(belts) // 2].key])
        j = judge(d, cut, t)
        self.assertFalse(j.verdict.complete)
        lines = result_text(j)
        self.assertTrue(lines)
        self.assertEqual([x for x in lines if FRACTION_PAIR.search(x or "")], [])
        for f in j.findings:
            m = re.fullmatch(r"(-?[\d.]+),(-?[\d.]+)", f.where or "")
            if m:
                self.assertNotIn(".", f.where, f.text())

    def test_G1_the_sweep_sees_a_fraction_where_one_hides(self):
        """The sweep's own check: a pair ``1.5,2`` in text, and an inserter whose drop vector is
        the game's ``0,-1.2``, are found; rates (``2.5/s``) are not positions."""
        self.assertTrue(FRACTION_PAIR.search("e x/y iron-chest 1.5,2"))
        self.assertTrue(FRACTION_PAIR.search("drop at (3, -0.5)"))
        self.assertFalse(FRACTION_PAIR.search("asked 2.5/s, 3 hands at 12,5"))
        _label, _d, _t, r, _j = [x for x in routed() if x[0] == "long hands"][0]
        lay = r.layout
        ins = [e for e in lay.entities.values() if e.name.endswith("inserter")][0]
        bad = lay.with_entities(add=[ins.with_attrs(pick="0,1", drop="0,-1.2")])
        self.assertTrue([f for f in layout_faults(bad, "bad") if "drop=" in f])

    def test_G1_a_fractional_position_is_refused_where_one_is_accepted(self):
        """Accepted positions are whole: the layout text and an area refuse a half (G1, G23)."""
        from fk.geom import cells as gcells
        from fk.layout import text as fkp_text
        with self.assertRaises(Exception):
            gcells.area("0.5,0,3,3")
        with self.assertRaises(Exception):
            fkp_text.loads("fkp 3 design\ne a/b iron-chest 1.5,2\n")


if __name__ == "__main__":
    unittest.main()

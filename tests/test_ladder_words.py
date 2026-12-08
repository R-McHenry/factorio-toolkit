"""The words and files that carry the ladder's settings (router 5.0, W15; PLAN-ROUTER step 5:
"flags that the designer can use to decide them for themselves, as well as set weighting, and
accepting bottlenecks on any of them").

A rung is set in three places, the later laid over the earlier: the build script (``route
--ladder``), the ``.fk`` source (a body's ``ladder`` line, a net line's ``width``, ``lane`` and
``accept`` words) and the net's design file (``# ladder:``; ``tests/test_net_contract.py`` has
that one). Each test here routes and reads the ``RouteCtx`` the router ran with: the ladder a net
is routed under is the one written. The last class holds the compile key: a changed ladder
changes the unit's key, an unchanged one does not, and twins under one ladder still key alike.
"""
import os
import shutil
import tempfile
import unittest
from unittest import mock

from fkcore import design, expand, flow, ladder, lang, route, rungs
from fkcore.catalog import Catalog
from fkcore.elaborate import ElabError, elaborate

CAT = Catalog.load()
GAME = os.path.join(os.path.dirname(__file__), "..", "games", "redgreen")

# a sealed module with a ladder line of its own, a net with words on its line, a plain net
SRC = """
module Edge size 1x10 {{
  c = Chest<requester, item=iron-plate, rate=1> @(0, 0)
  b = Chest<provider> @(0, 9)
  net e: c -> b
  {module}
}}
m = Edge @(0, 0)
s = Chest<requester, item=copper-plate, rate=1> @(4, 0)
t = Chest<provider> @(4, 9)
u = Chest<requester, item=copper-plate, rate=1> @(8, 0)
v = Chest<provider> @(8, 9)
net top {words}: s -> t
net other: u -> v
{body}
"""


def placed(text):
    f = lang.parse(text, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    return flat, expand.expand_factory(flat, CAT)[0]


def said(lad):
    """A ladder as the words that make it from the default."""
    return rungs.text(rungs.diff(lad))


class _Ctx:
    """The ``RouteCtx`` of every ``route.route_layout`` run inside the ``with``."""

    def __enter__(self):
        self.got = []
        real = route.route_ctx

        def made(*a, **k):
            ctx = real(*a, **k)
            self.got.append(ctx)
            return ctx
        self.patch = mock.patch.object(route, "route_ctx", made)
        self.patch.start()
        return self

    def __exit__(self, *exc):
        self.patch.stop()

    def of(self, net):
        return said(self.got[-1].ladder_of(net))


class GrammarTest(unittest.TestCase):
    def test_the_words_and_the_build_scripts_short_form_are_one_grammar(self):
        words = rungs.parse("far off, ground weight 2, accept tier width, effort 5")
        self.assertEqual(words, (("far", "off", None, None), ("ground", None, 2, None),
                                 ("tier", None, None, True), ("width", None, None, True),
                                 ("effort", 5, None, None)))
        self.assertEqual(rungs.parse("far=off,ground=*2,tier=accept,width=accept,effort=5"),
                         words)
        self.assertEqual(rungs.text(words),
                         "far off, ground weight 2, tier accept, width accept, effort 5")
        self.assertEqual(rungs.parse(rungs.text(words)), words)
        self.assertEqual(rungs.parse("width=4*1.5+accept"), (("width", 4, 1.5, True),))
        self.assertEqual(rungs.parse(""), ())

    def test_a_setting_is_laid_over_a_ladder_part_by_part(self):
        base = ladder.Ladder()
        lad = rungs.laid(base, rungs.parse(
            "far off, count 3, fast-inserter only, lanes L, ground weight 2, width auto, "
            "tier fast-transport-belt accept, effort 5"))
        self.assertEqual(base, ladder.Ladder())                  # the given one is untouched
        self.assertEqual((lad.hands.far.mode, lad.hands.count.mode, lad.lanes.mode),
                         ("off", 3, "L"))
        self.assertEqual(lad.hands.types["fast-inserter"].mode, "only")
        self.assertFalse(lad.hands.allowed("inserter"))          # handopts: one type is fixed
        self.assertEqual((lad.ground.mode, lad.ground.weight), ("negotiate", 2.0))
        self.assertEqual((lad.width.mode, lad.tier.mode, lad.tier.accept, lad.effort),
                         ("auto", "fast-transport-belt", True, 5))
        # a weight alone keeps the mode, an accept alone keeps both
        again = rungs.laid(lad, rungs.parse("tier weight 3, ground accept"))
        self.assertEqual(again.tier, ladder.Choice("fast-transport-belt", 3.0, True))
        self.assertEqual(again.ground, ladder.Choice("negotiate", 2.0, True))
        # the words that make a ladder from the default read back to it
        self.assertEqual(rungs.laid(base, rungs.parse(said(again))), again)
        self.assertEqual(said(base), "")

    def test_rungs_two_to_six_are_off_until_a_word_turns_them_on(self):
        # Rory 12-07: rung 1 is the only automatic rung; the ground rung negotiates and does
        # not climb; "would" asks for what an off rung would buy (never by default)
        base = ladder.Ladder()
        self.assertEqual([base.lanes.mode, base.branch.mode, base.ground.mode, base.width.mode,
                          base.tier.mode], ["off", "off", "negotiate", "off", "off"])
        self.assertFalse(base.would)
        on = rungs.laid(base, rungs.parse("lanes auto, branch auto, ground auto, width auto, "
                                          "tier red, would"))
        self.assertEqual([on.lanes.mode, on.branch.mode, on.ground.mode, on.width.mode,
                          on.tier.mode, on.would], ["auto", "auto", "auto", "auto", "red", True])
        self.assertEqual(rungs.parse("ground negotiate, would"),
                         (("ground", "negotiate", None, None), ("would", True, None, None)))
        self.assertEqual(said(rungs.laid(base, rungs.parse("would"))), "would")
        self.assertEqual(rungs.laid(base, rungs.parse(said(on))), on)
        # "would" changes only what a line says: no route is laid again for it
        self.assertEqual(rungs.routing(rungs.laid(base, rungs.parse("would"))), base)
        for bad, says in (("would yes", "would is one word"),
                          ("ground maybe", "negotiate (the default")):
            with self.assertRaises(ValueError, msg=bad) as e:
                rungs.parse(bad)
            self.assertIn(says, str(e.exception), bad)

    def test_the_tier_rung_takes_the_tier_words_the_climb_names(self):
        # the join: the climb's line says "tier red fits and would meet it"; those words read
        for word in ("yellow", "red", "blue", "turbo"):
            self.assertEqual(rungs.parse(f"tier {word}"), (("tier", word, None, None),))

    def test_an_accept_is_no_part_of_what_is_laid(self):
        base = ladder.Ladder()
        acc = rungs.laid(base, rungs.parse("accept tier far"))
        self.assertEqual(rungs.accepted(acc), ("far", "tier"))
        self.assertEqual(rungs.routing(acc), base)
        self.assertNotEqual(rungs.routing(rungs.laid(base, rungs.parse("far off"))), base)

    def test_a_word_that_is_no_setting_is_refused_in_the_designers_words(self):
        for bad, says in (("far maybe", "far takes auto, off or last"),
                          ("nope off", "nope is no rung"),
                          ("width 3", "an even"),
                          ("count 0", "whole number of hands"),
                          ("lanes both", "auto, off, L or R"),
                          ("ground weight 0", "above 0"),
                          ("ground weight", "written once, with a number"),
                          ("far off last", "one mode"),
                          ("accept", "accept names a rung"),
                          ("accept nothing", "is no rung"),
                          ("effort lots", "whole number of climbs"),
                          ("tier", "say what of it")):
            with self.assertRaises(ValueError, msg=bad) as e:
                rungs.parse(bad)
            self.assertIn(says, str(e.exception), bad)


class SourceWordsTest(unittest.TestCase):
    def test_the_net_line_and_the_ladder_line_parse(self):
        f = lang.parse("a = Chest<requester, item=iron-plate, rate=1> @(0, 0)\n"
                       "b = Chest<provider> @(0, 9)\n"
                       "ladder: far off, accept tier\n"
                       "ladder e, a: ground weight 2\n"
                       "net e width auto hold accept tier lanes straight: a -> b\n"
                       "net g width 2 accept far: a -> b\n", "t.fk")
        self.assertEqual([(ln.names, rungs.text(ln.settings)) for ln in f.body.ladders],
                         [([], "far off, tier accept"), (["e", "a"], "ground weight 2")])
        e, g = f.body.nets
        self.assertEqual((e.width, e.hold, e.straight, rungs.text(e.rungs)),
                         (1, True, True, "width auto, tier accept, lanes accept"))
        self.assertEqual((g.width, rungs.text(g.rungs)), (2, "far accept"))
        # an instance, a net and a module may still be named ladder, accept or width
        f = lang.parse("ladder = Chest<requester, item=iron-plate, rate=1> @(0, 0)\n"
                       "accept = Chest<provider> @(0, 9)\nnet width: ladder -> accept\n", "t.fk")
        self.assertEqual(([i.name for i in f.body.insts], f.body.nets[0].name, f.body.ladders),
                         (["ladder", "accept"], "width", []))
        for bad in ("ladder: far maybe", "ladder:", "ladder x:", "net e accept: a -> b",
                    "net e accept nothing: a -> b", "ladder: effort -1"):
            with self.assertRaises(lang.FkSyntaxError, msg=bad):
                lang.parse(bad + "\n", "t.fk")

    def test_the_words_reach_the_flat_netlist_by_scope(self):
        flat, _lay = placed(SRC.format(module="ladder: far off", words="lane L accept tier",
                                       body="ladder: effort 4\nladder top, m: ground weight 2"))
        self.assertEqual({k: rungs.text(v) for k, v in flat.ladders.items()},
                         {"": "effort 4", "m": "far off, ground weight 2"})
        self.assertEqual({k: rungs.text(v) for k, v in flat.net_ladders.items()},
                         {"top": "tier accept, ground weight 2"})
        lads = rungs.resolve(flat)
        ctx = ladder.RouteCtx(ladders=lads)
        self.assertEqual({n: said(ctx.ladder_of(n)) for n in flat.nets},
                         {"m/e": "far off, ground weight 2, effort 4",
                          # `lane L` on the line is the lanes rung fixed at L
                          "top": "lanes L, ground weight 2, tier accept, effort 4",
                          "other": "effort 4"})

    def test_a_ladder_line_names_what_its_body_has(self):
        for body, says in (("ladder nobody: far off", "nobody is no net and no instance"),
                           ("ladder top: stack-insertr off", None),
                           ("ladder top: burner-fast-inserter off", "is no inserter of this game"),
                           ("ladder top: tier warp-belt", "no such belt")):
            with self.assertRaises((ElabError, lang.FkSyntaxError), msg=body) as e:
                placed(SRC.format(module="", words="", body=body))
            if says:
                self.assertIn(says, str(e.exception), body)
        # the line's own width stands; a ladder line may weigh or accept it, not change it
        wide = ("d0 = Chest<requester, item=iron-plate, rate=3/s> @(2, 2)\n"
                "d1 = Chest<requester, item=iron-plate, rate=3/s> @(2, 5)\n"
                "k0 = Chest<provider> @(30, 2)\nk1 = Chest<provider> @(30, 5)\n"
                "net plates width 4: d0, d1 -> k0, k1\n")
        with self.assertRaises(ElabError) as e:
            placed(wide + "ladder plates: width auto\n")
        self.assertIn("is width 4 on its own line", str(e.exception))
        flat, _lay = placed(wide + "ladder plates: width weight 2 accept\n")
        self.assertEqual(said(ladder.RouteCtx(ladders=rungs.resolve(flat)).ladder_of("plates")),
                         "width 4 weight 2 accept")


class RoutedLadderTest(unittest.TestCase):
    """The ladder a net is routed with is the one written: build < module < net."""

    def test_the_sources_words_with_no_build_script(self):
        # route_layout alone (a tool, a test): the source's words are read
        flat, lay = placed(SRC.format(module="ladder: far off, effort 2",
                                      words="accept tier", body="ladder: effort 4"))
        with _Ctx() as c:
            r = route.route_layout(flat, lay, CAT)
        self.assertFalse(r.failed, r.lines)
        self.assertEqual((c.of("other"), c.of("m/e"), c.of("top")),
                         ("effort 4", "far off, effort 2", "tier accept, effort 4"))
        # a net's own line is over its module's
        flat, lay = placed(SRC.format(module="ladder: far off\n  ladder e: far auto, accept far",
                                      words="", body=""))
        with _Ctx() as c:
            route.route_layout(flat, lay, CAT)
        self.assertEqual((c.of("m/e"), c.of("top")), ("far auto accept", ""))
        # a caller's own ladders are the ones routed with, as they are
        with _Ctx() as c:
            route.route_layout(flat, lay, CAT, ladders={"": ladder.Ladder(effort=9)})
        self.assertEqual((c.of("m/e"), c.of("top")), ("effort 9", "effort 9"))

    def test_the_build_script_under_the_module_under_the_net(self):
        d = tempfile.mkdtemp(prefix="fkladder-")
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        shutil.copy(os.path.join(GAME, "nauvis.surface"), d)
        with open(os.path.join(GAME, "nauvis.build.fkb"), encoding="utf-8") as fh:
            script = fh.read()
        self.assertIn("--hand any", script)
        script = script.replace("--hand any",
                                '--hand any --ladder "far auto, ground weight 3, effort 5"')
        with open(os.path.join(d, "nauvis.build.fkb"), "w", encoding="utf-8") as fh:
            fh.write(script)
        with open(os.path.join(d, "main.fk"), "w", encoding="utf-8") as fh:
            fh.write(SRC.format(module="ladder: far off", words="accept tier",
                                body="ladder top: ground weight 2"))
        with _Ctx() as c:
            code, _ctx = flow.run(os.path.join(d, "nauvis.build.fkb"), cat=CAT,
                                  echo=lambda _line: None, to="route")
        self.assertEqual(code, 0)
        self.assertEqual(c.of("other"), "far auto, ground weight 3, effort 5")       # the build
        self.assertEqual(c.of("m/e"), "far off, ground weight 3, effort 5")          # its module
        self.assertEqual(c.of("top"),                                                # its line
                         "far auto, ground weight 2, tier accept, effort 5")
        with open(os.path.join(d, "out", "route.txt"), encoding="utf-8") as fh:
            route_txt = fh.read()
        self.assertIn("main: ladder: far auto, ground weight 3, effort 5 (route --ladder)",
                      route_txt)
        self.assertIn("main: ladder m: far off (the source)", route_txt)
        self.assertIn("main: ladder top: tier accept, ground weight 2 (the source)", route_txt)
        # each net's file records the ladder its route was laid under
        recs = design.read_all(os.path.join(d, "out"), "main")
        self.assertEqual({n: r["used"] for n, r in recs.items()},
                         {"other": c.of("other"), "m/e": c.of("m/e"), "top": c.of("top")})

    def test_a_build_script_setting_that_does_not_read_stops_the_build(self):
        with self.assertRaises(flow.FlowError) as e:
            flow.s_route(None, ["--ladder", "far=maybe"])
        self.assertIn("route --ladder: far maybe: far takes", str(e.exception))


CELL = """
module Gears size 20x10 {{
  c = Chest<requester, item=iron-plate, rate=1> @(1, 2)
  a = Assembler<recipe=iron-gear-wheel> @(8, 1)
  b = Chest<provider> @(18, 5)
  net fe{fe}: c -> a
  net g: a -> b
  {module}
}}
ga = Gears @(0, 0)
gb = Gears @(0, 12)
s = Chest<requester, item=copper-plate, rate=1> @(30, 0)
t = Chest<provider> @(30, 9)
net top: s -> t
{body}
"""


def keys(module="", fe="", body="", **kw):
    flat, lay = placed(CELL.format(module=module, fe=fe, body=body))
    r = route.route_layout(flat, lay, CAT, **kw)
    assert not r.failed, r.failed
    return r.compiled["ga"]["key"], r.compiled["gb"]["key"], r.compiled["gb"]["from"]


class StoreKeyTest(unittest.TestCase):
    """A changed ladder changes the unit's store key; an unchanged one does not."""

    @classmethod
    def setUpClass(cls):
        cls.bare = keys()

    def test_twins_under_one_ladder_key_alike(self):
        ga, gb, how = self.bare
        self.assertEqual((ga, how), (gb, "twin ga"))
        ga2, gb2, how2 = keys(module="ladder: far off")
        self.assertEqual((ga2, how2), (gb2, "twin ga"))
        self.assertNotEqual(ga2, ga)

    def test_a_changed_ladder_changes_the_key_and_an_unchanged_one_does_not(self):
        ga = self.bare[0]
        self.assertEqual(keys()[0], ga)
        off = keys(module="ladder: far off")[0]
        self.assertEqual(keys(module="ladder: far off")[0], off)
        got = {"bare": ga, "module far off": off,
               "module effort": keys(module="ladder: effort 5")[0],
               "net accept": keys(fe=" accept tier")[0],
               "net line": keys(module="ladder fe: ground weight 2")[0]}
        self.assertEqual(len(set(got.values())), len(got), got)
        # the build's setting and the module's own line make one ladder for the unit: one key
        self.assertEqual(keys(ladders={"": ladder.Ladder(effort=5)})[0], got["module effort"])
        # a setting written at its default is no change
        self.assertEqual(keys(module="ladder: far last, width off")[0], ga)

    def test_a_ladder_outside_the_unit_is_no_part_of_its_key(self):
        ga = self.bare[0]
        self.assertEqual(keys(body="ladder top: far off, accept tier")[0], ga)
        # one instance's own ladder: its key moves, its twin's stays
        ga2, gb2, how = keys(body="ladder gb: far off")
        self.assertEqual(ga2, ga)
        self.assertNotEqual(gb2, ga)
        self.assertNotEqual(how, "twin ga")


if __name__ == "__main__":
    unittest.main()

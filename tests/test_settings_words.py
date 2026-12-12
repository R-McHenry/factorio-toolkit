"""SPEC P2: the router lays each net under the settings written for it, under plain names, and
nothing escalates on its own (Rory 12-08: "we really dont need the ladder at all, just a router
that accepts settings under plain names").

A setting is written in three places, the later laid over the earlier: the build script (``route
--settings``; ``--ladder`` the older name), the ``.fk`` source (a body's ``settings`` line,
``ladder`` the older word; a net line's ``accept`` words) and the net's design file
(``# ladder:``; ``tests/test_net_contract.py`` has that one). The tests route and read the
``RouteCtx`` the router ran with: the settings a net is routed under are the ones written. The
last class holds the compile key.
"""
import types
import os
import shutil
import tempfile
import unittest
from unittest import mock

from fkcore import routestep
from fkcore import centres, design, expand, lang, route, routesettings, settingwords
from fkcore import buildrun
from fkcore.steps import StepError
from fkcore.catalog import Catalog
from fkcore.elaborate import ElabError, elaborate

CAT = Catalog.load()
GAME = os.path.join(os.path.dirname(__file__), "..", "games", "redgreen")

# a sealed module with a settings line of its own, a net with words on its line, a plain net
SRC = """
module Edge box (0,0) (0,9) {{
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


def said(s):
    """Settings as the words that make them from the defaults."""
    return settingwords.text(settingwords.diff(s))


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
        return said(self.got[-1].settings_of(net))


class GrammarTest(unittest.TestCase):
    def test_the_words_and_the_build_scripts_short_form_are_one_grammar(self):
        words = settingwords.parse("far off, ground weight 2, accept share count, share off")
        self.assertEqual(words, (("far", "off", None, None), ("ground", None, 2, None),
                                 ("share", None, None, True), ("count", None, None, True),
                                 ("share", "off", None, None)))
        self.assertEqual(settingwords.parse("far=off,ground=*2,accept+share+count,share=off"),
                         words)
        self.assertEqual(settingwords.parse(settingwords.text(words)), words)
        self.assertEqual(settingwords.parse(""), ())
        base = routesettings.NetSettings()
        got = settingwords.laid(base, settingwords.parse(
            "far off, count 3, fast-inserter only, ground weight 2, share off"))
        self.assertEqual(base, routesettings.NetSettings())         # the given one is untouched
        self.assertEqual((got.hands.far.mode, got.hands.count.mode, got.share.mode),
                         ("off", 3, "off"))
        self.assertFalse(got.hands.allowed("inserter"))             # one type is fixed
        self.assertEqual((got.ground.mode, got.ground.weight), ("negotiate", 2.0))
        self.assertEqual(settingwords.laid(base, settingwords.parse(said(got))), got)
        self.assertEqual(said(base), "")

    def test_the_climbs_words_are_refused_and_say_what_to_write(self):
        # 12-08: lanes, branch, width, tier, effort and would were the climb's
        for bad, says in (("width auto", "own line's `width N`"),
                          ("tier red", "`tier` step"),
                          ("effort 5", "effort: no such setting: a route is laid under"),
                          ("would", "would: no such setting: a route is laid under"),
                          ("lanes L", "`lane L`"),
                          ("accept tier", "`tier` step"),
                          ("far maybe", "far takes auto, off or last"),
                          ("nope off", "nope is no setting"),
                          ("ground weight 0", "above 0")):
            with self.assertRaises(ValueError, msg=bad) as e:
                settingwords.parse(bad)
            self.assertIn(says, str(e.exception), bad)
        # a net file written before 12-08 still reads, its climb words passed over
        self.assertEqual(settingwords.parse("far off, width auto, accept tier far, effort 5",
                                            lenient=True),
                         (("far", "off", None, None), ("far", None, None, True)))

    def test_an_accept_is_no_part_of_what_is_laid(self):
        base = routesettings.NetSettings()
        acc = settingwords.laid(base, settingwords.parse("accept share far"))
        self.assertEqual(settingwords.accepted(acc), ("far", "share"))
        self.assertEqual(settingwords.routing(acc), base)
        self.assertEqual(settingwords.limits(acc), ("accepted: far", "accepted: share"))
        off = settingwords.laid(base, settingwords.parse("share off"))
        self.assertEqual(settingwords.limits(off), ("share off",))
        self.assertEqual(settingwords.limits(base), ())


class SourceWordsTest(unittest.TestCase):
    def test_the_settings_line_the_ladder_line_and_the_net_line_parse(self):
        f = lang.parse("a = Chest<requester, item=iron-plate, rate=1> @(0, 0)\n"
                       "b = Chest<provider> @(0, 9)\n"
                       "settings: far off, accept share\n"
                       "ladder e, a: ground weight 2\n"
                       "net e hold accept far straight: a -> b\n", "t.fk")
        self.assertEqual([(ln.names, settingwords.text(ln.settings)) for ln in f.body.ladders],
                         [([], "far off, share accept"), (["e", "a"], "ground weight 2")])
        e, = f.body.nets
        self.assertEqual((e.hold, e.straight, settingwords.text(e.rungs)), (True, True,
                                                                          "far accept"))
        # an instance and a net may still be named settings, ladder or accept
        f = lang.parse("settings = Chest<requester, item=iron-plate, rate=1> @(0, 0)\n"
                       "accept = Chest<provider> @(0, 9)\nnet ladder: settings -> accept\n",
                       "t.fk")
        self.assertEqual(([i.name for i in f.body.insts], f.body.nets[0].name, f.body.ladders),
                         (["settings", "accept"], "ladder", []))
        for bad in ("settings: far maybe", "settings:", "net e accept: a -> b",
                    "net e width auto: a -> b", "settings: effort 5"):
            with self.assertRaises(lang.FkSyntaxError, msg=bad):
                lang.parse(bad + "\n", "t.fk")

    def test_the_words_reach_the_routes_by_scope(self):
        flat, _lay = placed(SRC.format(module="settings: far off", words="accept share",
                                       body="settings: count 2\nsettings top, m: ground weight 2"))
        ctx = routesettings.RouteCtx(net_settings=settingwords.resolve(flat))
        self.assertEqual({n: said(ctx.settings_of(n)) for n in flat.nets},
                         {"m/e": "far off, count 2, ground weight 2",
                          "top": "count 2, ground weight 2, share accept",
                          "other": "count 2"})
        with self.assertRaises(ElabError) as e:
            placed(SRC.format(module="", words="", body="settings nobody: far off"))
        self.assertIn("nobody is no net and no instance", str(e.exception))


class RoutedTest(unittest.TestCase):
    """SPEC P2: a net is routed under the settings written (build < module < net), and the
    route step says no climb, no rung."""

    def test_the_build_script_under_the_module_under_the_net(self):
        d = tempfile.mkdtemp(prefix="fksettings-")
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        shutil.copy(os.path.join(GAME, "nauvis.surface"), d)
        with open(os.path.join(GAME, "nauvis.build.py"), encoding="utf-8") as fh:
            script = fh.read()
        self.assertIn("hand='any', ug='yellow')", script)
        script = script.replace("hand='any', ug='yellow')",
                                "hand='any', ug='yellow', settings='far auto, ground weight 3')")
        with open(os.path.join(d, "nauvis.build.py"), "w", encoding="utf-8") as fh:
            fh.write(script)
        with open(os.path.join(d, "main.fk"), "w", encoding="utf-8") as fh:
            fh.write(SRC.format(module="settings: far off", words="accept share",
                                body="settings top: ground weight 2"))
        with _Ctx() as c:
            got = buildrun.run(os.path.join(d, "nauvis.build.py"), echo=lambda _line: None,
                               until="route", resume=False)
        self.assertEqual(got.code, 0, got.lines())
        self.assertEqual(c.of("other"), "far auto, ground weight 3")                 # the build
        self.assertEqual(c.of("m/e"), "far off, ground weight 3")                    # its module
        self.assertEqual(c.of("top"), "far auto, ground weight 2, share accept")     # its line
        with open(os.path.join(d, "out", "route.txt"), encoding="utf-8") as fh:
            route_txt = fh.read()
        self.assertIn("main: settings: far auto, ground weight 3 (route(settings=...))", route_txt)
        self.assertIn("main: settings m: far off (the source)", route_txt)
        for word in ("climb", "rung", "ladder"):
            self.assertNotIn(word, route_txt.lower())
        recs = design.read_all(os.path.join(d, "out"), "main")
        self.assertEqual({n: r["used"] for n, r in recs.items()},
                         {"other": c.of("other"), "m/e": c.of("m/e"), "top": c.of("top")})

    def test_a_build_script_setting_that_does_not_read_stops_the_build(self):
        with self.assertRaises(StepError) as e:
            routestep.settings(types.SimpleNamespace(plan_steps=[], fresh=False, layouts={},
                                                     previous={}, cat=CAT),
                               {"settings": "far=maybe"})
        self.assertIn("route(settings=...): far maybe: far takes", str(e.exception))


CELL = """
module Gears box (0,0) (19,9) {{
  c = Chest<requester, item=iron-plate, rate=1> @(1, 2)
  a = Assembler<recipe=iron-gear-wheel> @(9, 2)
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
    r = route.route_layout(flat, centres.enter(lay, CAT), CAT, **kw)
    assert not r.failed, r.failed
    return r.compiled["ga"]["key"], r.compiled["gb"]["key"], r.compiled["gb"]["from"]


class StoreKeyTest(unittest.TestCase):
    """Changed settings change the unit's store key; unchanged ones do not; twins under one
    setting key alike; a setting outside the unit is no part of its key."""

    def test_the_key_follows_the_units_own_settings(self):
        ga, gb, how = keys()
        self.assertEqual((ga, how), (gb, "twin ga"))
        ga2, gb2, how2 = keys(module="settings: far off")
        self.assertEqual((ga2, how2), (gb2, "twin ga"))
        self.assertNotEqual(ga2, ga)
        self.assertEqual(keys(module="settings: far last")[0], ga)       # written at its default
        self.assertEqual(keys(body="settings top: far off")[0], ga)      # outside the unit
        ga3, gb3, how3 = keys(body="settings gb: far off")
        self.assertEqual(ga3, ga)
        self.assertNotEqual((gb3, how3), (ga, "twin ga"))


if __name__ == "__main__":
    unittest.main()

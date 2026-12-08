"""fkcore.supply and the grouped alerts, on fixture reads shaped like the first V1 run's (2026-10-20):
ghosts the network holds nothing for, recipes nobody researched, nothing researching."""
import unittest

from fkcore import alerts, link, supply
from fkcore.sense import Verdict

RED = [{"name": "automation-science-pack", "amount": 1}]


def tech(name, count, ingredients=None, trigger=None, researched=False, pre=()):
    t = {"name": name, "researched": researched, "enabled": True, "count": count,
         "ingredients": ingredients if ingredients is not None else RED,
         "prerequisites": [{"name": p, "researched": done} for p, done in pre], "unlocks": []}
    if trigger:
        t["trigger"] = trigger
    return t


RAW = {
    "tick": 124301, "force": "player", "surface": "nauvis", "networks": 1,
    "entities": [
        {"entity": "transport-belt", "item": "transport-belt", "stock": 0, "known": True,
         "enabled": True},
        {"entity": "electric-mining-drill", "item": "electric-mining-drill", "stock": 0,
         "known": True, "enabled": False,
         "tech": tech("electric-mining-drill", 25, pre=[("automation-science-pack", False)])},
        {"entity": "medium-electric-pole", "item": "medium-electric-pole", "stock": 93,
         "known": True, "enabled": False, "tech": tech("electric-energy-distribution-1", 120)},
        {"entity": "iron-chest", "item": "iron-chest", "stock": 4, "known": True, "enabled": True},
    ],
    "recipes": [{"recipe": "automation-science-pack", "known": True, "enabled": False,
                 "tech": tech("automation-science-pack", 0, [],
                              {"type": "craft-item", "item": "lab", "count": 1})}],
    "research": {"current": None, "queue": {}, "labs": 0, "researched": 4},
}


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


class SupplyTest(unittest.TestCase):
    def setUp(self):
        self.sup = supply.from_raw(RAW)

    def test_ghost_states(self):
        self.assertEqual(supply.ghost_state(self.sup, "transport-belt", 204)[0], "SHORT")
        state, why = supply.ghost_state(self.sup, "electric-mining-drill", 18)
        self.assertEqual(state, "needs-research")
        self.assertIn("research electric-mining-drill (25 automation-science-pack; first: "
                      "automation-science-pack)", why)
        # in the network: robots can build it, locked recipe or not
        self.assertEqual(supply.ghost_state(self.sup, "medium-electric-pole", 10)[0], None)
        state, why = supply.ghost_state(self.sup, "iron-chest", 6)
        self.assertEqual(state, "SHORT")
        self.assertIn("the network holds 4 of 6 iron-chest", why)

    def test_mark_ghosts(self):
        vs = [Verdict("ghost", "transport-belt", 1.5, 1.5), Verdict("ghost", "iron-chest", 3.5, 1.5),
              Verdict("ghost", "medium-electric-pole", 5.5, 1.5), Verdict("ok", "transport-belt", 0.5, 0.5)]
        supply.mark_ghosts(vs, self.sup)
        self.assertEqual([v.verdict for v in vs], ["ghost SHORT", "ghost", "ghost", "ok"])

    def test_bom_lines_and_checks(self):
        need = {"transport-belt": 204, "electric-mining-drill": 18, "medium-electric-pole": 12}
        lines, checks = supply.bom(need, self.sup, ["automation-science-pack"])
        self.assertTrue(lines[0].startswith("STOCK: robots can build 1 of 3 kinds now; SHORT 204 "
                                            "transport-belt, 18 electric-mining-drill; needs-research "
                                            "electric-mining-drill, recipe automation-science-pack"),
                        lines[0])
        codes = sorted((c.code, c.where) for c in checks)
        self.assertEqual(codes, [("needs-research", "electric-mining-drill"),
                                 ("needs-research", "recipe automation-science-pack"),
                                 ("short-stock", "electric-mining-drill"),
                                 ("short-stock", "transport-belt")])
        lock = next(c for c in checks if c.where == "recipe automation-science-pack")
        self.assertIn("trigger: craft lab", lock.msg)

    def test_research_line(self):
        loud = supply.research_line(self.sup.research)
        self.assertTrue(loud.startswith("RESEARCH: NONE"), loud)
        self.assertIn("0 labs", loud)
        busy = supply.research_line({"current": "automation", "progress": 0.45,
                                     "queue": ["automation", "logistics"], "labs": 2})
        self.assertEqual(busy, "research: automation 45%; queue: logistics; 2 labs")
        self.assertIn("0 labs: it will not move",
                      supply.research_line({"current": "automation", "labs": 0}))

    def test_cost_text(self):
        self.assertEqual(supply.cost_text(tech("automation-2", 40, RED + [
            {"name": "logistic-science-pack", "amount": 1}])),
            "40 automation-science-pack + 40 logistic-science-pack")
        self.assertEqual(supply.cost_text(tech("x", 0, [], {"type": "craft-item", "item": "lab",
                                                            "count": 1})), "trigger: craft lab")
        # 92-sim-cli: what Factorio 2.1 gives per trigger type, as the planner read it
        for trig, text in (
                ({"type": "mine-entity", "entities": ["crude-oil"]}, "mine crude-oil"),
                ({"type": "craft-item", "item": "iron-plate", "count": 50}, "craft 50 iron-plate"),
                ({"type": "build-entity", "entity": "asteroid-collector"},
                 "build asteroid-collector"),
                ({"type": "capture-spawner"}, "capture a spawner"),
                ({"type": "create-space-platform"}, "create a space platform"),
                ({"type": "send-item-to-orbit", "item": "iron-plate"},
                 "send iron-plate to orbit"),
                ({"type": "craft-fluid", "fluid": "steam", "count": 100}, "make 100 steam"),
                ({"type": "mine-entity", "entities": ["a", "b", "c", "d", "e"]},
                 "mine a or b or c (or 2 more)"),
                ({"type": "new-kind", "item": "x"}, "new-kind x"),
                ({"type": "mine-entity"}, "mine-entity")):
            self.assertEqual(supply.trigger_text(trig), text)
            self.assertEqual(supply.cost_text(tech("x", 0, [], trig)), "trigger: " + text)

    def test_trigger_line_names_what_it_mines(self):
        """92-sim-cli: `fk tech oil-processing` said `cost mine  x1` (2.1's mine-entity trigger names
        entities, not an entity)."""
        t = tech("oil-processing", 0, [], {"type": "mine-entity", "entities": ["crude-oil"]})
        t["prerequisites"] = [{"name": "oil-gathering", "researched": False}]
        out = supply.tech_lines({"asks": [{"asked": "oil-processing", "kind": "tech",
                                           "techs": [t]}]})
        self.assertEqual(out[0], "  tech oil-processing: NOT researched; trigger: mine crude-oil "
                                 "(no packs); research first: oil-gathering")

    def test_lua_reads_what_2_1_has(self):
        """92-sim-cli: a 2.1 recipe has `categories` and no `category` (`fk recipes NAME` stopped on
        "LuaRecipe doesn't contain key category"); a mine-entity trigger has `entities`."""
        import re
        from fkcore import learn, techcost
        lua = supply.lua_recipes("player", ["requester-chest"], "t")
        self.assertIn("local function rcats(r)", lua)
        self.assertIn("pcall(function() return r.category end)", lua)
        self.assertIn("r.categories", lua)
        self.assertIn("tr.entities", lua)
        # no bare read of .category on a recipe outside a pcall, in any of the three chunks
        for name, text in (("supply", lua), ("techcost", techcost.LUA_DUMP),
                           ("learn", _read(learn.__file__))):
            for line in text.splitlines():
                if re.search(r"\br\.category\b", line):
                    self.assertTrue("pcall" in line or "g(r, 'category') and" in line,
                                    f"{name}: {line.strip()}")
        self.assertIn("tr.entities", techcost.LUA_DUMP)
        self.assertIn("tr.entities", supply.lua_add_research("player", "nauvis", ["x"]))

    def test_tech_lines(self):
        data = {"asks": [{"asked": "electric-mining-drill", "kind": "recipe",
                          "recipe": "electric-mining-drill", "enabled": False,
                          "techs": [tech("electric-mining-drill", 25,
                                         pre=[("automation-science-pack", False)])]},
                         {"asked": "nope", "kind": "unknown"}]}
        out = supply.tech_lines(data)
        self.assertEqual(out[0], "electric-mining-drill: recipe needs-research: research it first")
        self.assertIn("tech electric-mining-drill: NOT researched; cost 25 automation-science-pack; "
                      "research first: automation-science-pack", out[1])
        self.assertIn("nope: no technology, recipe or item of that name", out)

    def test_recipe_and_available_lines(self):
        rec = supply.recipe_lines({"rows": [
            {"name": "lab", "enabled": True, "by": None},
            {"name": "assembling-machine-1", "enabled": False, "by": "automation",
             "by_researched": False}]})
        self.assertEqual(rec[0], "recipes: 2 read, 1 enabled, 1 locked")
        self.assertIn("assembling-machine-1", rec[1])
        self.assertIn("by automation (not researched)", rec[1])
        av = supply.available_lines({"techs": [tech("automation", 10), tech("automation-science-pack",
                                                                           0, [], {"type": "craft-item",
                                                                                   "item": "lab"})],
                                     "research": RAW["research"]})
        self.assertTrue(av[0].startswith("research available now: 2"))   # the footer has the state
        self.assertIn("automation-science-pack", av[1])     # a trigger first: nothing to wait for
        self.assertIn("trigger: craft lab", av[1])

    def test_packs_filter_and_unlocks(self):
        def t(name, packs, unl=()):
            return {"name": name, "count": 50, "unlocks": list(unl),
                    "ingredients": [{"name": p, "amount": 1} for p in packs]}
        data = {"techs": [t("gates", ["automation-science-pack", "logistic-science-pack"],
                            ["gate"]),
                          t("land-mine", ["automation-science-pack", "logistic-science-pack",
                                          "military-science-pack"], ["land-mine"]),
                          t("lamp", ["automation-science-pack"], ["small-lamp"])]}
        packs = supply.pack_names(["red", "green"])
        self.assertEqual(packs, {"automation-science-pack", "logistic-science-pack"})
        self.assertEqual(supply.pack_names(["military"]), {"military-science-pack"})
        out = supply.available_lines(data, packs)
        self.assertIn("2 taking only automation-science-pack, logistic-science-pack", out[0])
        self.assertEqual([l.split()[0] for l in out[1:]], ["gates", "lamp"])
        self.assertTrue(out[1].endswith("-> gate"))
        self.assertEqual(len(supply.available_lines(data)), 4)

    def test_the_lua_is_safe(self):
        for lua in (supply.lua_read("player", "nauvis", ["transport-belt"], ["lab"], "t"),
                    supply.lua_tech("player", ["automation"], "t"),
                    supply.lua_recipes("player", [], "t"),
                    supply.lua_available("player", "nauvis", "t"),
                    supply.lua_add_research("player", "nauvis", ["automation"]),
                    supply.lua_add_research("player", "nauvis", ["automation-2"], first=True)):
            link.assert_safe(lua)
            for line in lua.splitlines():
                self.assertFalse("--" in line and not line.strip().startswith("--"), line)


class GroupedAlertsTest(unittest.TestCase):
    def test_a_ghost_flood_is_one_line_with_stock(self):
        sup = supply.from_raw(RAW)
        def entry(i, target):
            return {"alert": {"type": "no_material_for_construction", "surface": "nauvis", "x": i,
                              "y": 0, "target": target, "ghost": True, "tick": 100}, "first": 100,
                    "pushed": 100}
        new = [entry(i, "transport-belt") for i in range(204)]
        new += [entry(300 + i, "electric-mining-drill") for i in range(18)]
        out = alerts.lines(new, [], [], 200, sup)
        self.assertEqual(len(out), 1)
        self.assertTrue(out[0].startswith("alert no_material_for_construction x222: 204 "
                                          "transport-belt (the network holds 0), 18 "
                                          "electric-mining-drill (needs-research:"), out[0])

    def test_a_few_alerts_stay_one_line_each(self):
        e = {"alert": {"type": "entity_destroyed", "surface": "nauvis", "x": 1, "y": 2,
                       "target": "wooden-chest", "tick": 5}, "first": 5, "pushed": 5}
        self.assertEqual(alerts.lines([e], [], [], 10),
                         ["alert entity_destroyed: wooden-chest at nauvis 1,2 (raised at tick 5)"])


if __name__ == "__main__":
    unittest.main()

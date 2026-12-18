"""Forms that name a game fact, against a private game (M36, M38, M39), and the copper wires of
poles after a write (Y15, Y16).

- M36: every belt tier the game has has one underground and one splitter at its belt speed, the
  ones ``$belt.underground`` / ``$belt.splitter`` name; a pasted Literal of them stands in the
  game with those speeds, the undergrounds paired.
- M38: ``set m: modules = [...]`` is honoured by the game: a free paste of an assembler, a
  furnace, a lab and a drill holds the modules slot by slot; a ghost paste carries them as the
  ghost's item requests.
- M39: ``port p: in @m.fluidN`` stands where the game's pipe connection of prototype box N is,
  for a chemical plant, an oil refinery and an assembling machine 3 with a fluid recipe, at four
  turns; and the entity the game built has a connection there for every box its recipe uses.
- Y15: the same save with the same actions gives the same wires, and nothing changes them while
  time runs. Y16: a pole that dies and is rebuilt from its ghost keeps its wires; a pole lost
  with no ghost is pasted again by the same paste, with its wires.

Skipped unless env ``FK_FACTORIO`` names the game's executable and ``FK_LIVE=1``. One server for
the module, in a folder ``tests26-live-*`` under ``C:\\fk\\.game``, stopped in ``tearDownClass``.
"""
import json
import math
import os
import shutil
import tempfile
import time
import unittest


EXE = os.environ.get("FK_FACTORIO")
LIVE = os.environ.get("FK_LIVE") == "1" and bool(EXE) and os.path.exists(EXE or "")

SIDE = {0: "n", 4: "e", 8: "s", 12: "w"}


def pole_layout(name, xs, y, pole="medium-electric-pole"):
    """Poles of one instance ``s`` in a row at ``xs``, with the copper wires the toolkit gives
    them (``wires_of``)."""
    from fk.circuits import copper as CU
    from fk.facts.catalog import Catalog
    from fk.geom import Node
    from fk.layout import InstRec, Layout
    lay = Layout(name=name, node=Node(name), insts={"s": InstRec("s", "S", 0, 0)})
    lay = lay.with_entities(add=[lay.entity(f"s/p{i}", pole, x, y, None, ())
                                 for i, x in enumerate(xs)])
    return lay._replace(wires=tuple(CU.wires_of(lay, Catalog.load())))


@unittest.skipUnless(LIVE, "a real game: set FK_FACTORIO to factorio.exe and FK_LIVE=1")
class LiveForms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fk.facts.catalog import Catalog
        from fk.game.server import game_root
        from fk.planner import game as pgame
        cls.cat = Catalog.load()
        os.makedirs(game_root(), exist_ok=True)
        cls.folder = tempfile.mkdtemp(prefix="tests26-live-", dir=game_root())
        cls.src = os.path.join(cls.folder, "src")
        os.makedirs(cls.src)
        cls.game = pgame.start(cls.folder, factorio=EXE)       # stops what it started on failure

    @classmethod
    def tearDownClass(cls):
        from fk.planner import game as pgame
        try:
            cls.game.stop()
        finally:
            gone = pgame.running(cls.folder) is None
            for _ in range(20 if gone else 0):
                shutil.rmtree(cls.folder, ignore_errors=True)
                if not os.path.exists(cls.folder):
                    break
                time.sleep(0.25)
            assert gone, f"the planner of {cls.folder} still runs"

    # -- helpers -------------------------------------------------------------------------------

    def lua_json(self, code):
        out = self.game.lua(code).strip()
        return json.loads(out.splitlines()[-1]) if out else None

    def design(self, name, text, files=None):
        from fk.design.elaborate import elaborate
        d = os.path.join(self.src, name)
        os.makedirs(d, exist_ok=True)
        for fn, body in (files or {}).items():
            with open(os.path.join(d, fn), "w", encoding="utf-8") as f:
                f.write(body)
        p = os.path.join(d, "design.fk")
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        des = elaborate(p, catalog=self.cat)
        self.assertEqual([f for f in des.findings if not f.warning], [], name)
        return des

    def paste(self, lay, name, ghosts=False):
        from fk.game import write as gwrite
        # forced (X10): the lab surface has no ground until a paste asks for it
        ch = gwrite.paste(self.game, lay, (0, 0, 0), name=name, ghosts=ghosts, forced=True,
                          catalog=self.cat)
        self.assertEqual([f for f in ch.findings if not f.warning], [], name)
        return ch

    # -- M36: tier mates -------------------------------------------------------------------------

    def game_belts(self):
        """{type: {name: belt_speed}} of the game's belt-family prototypes."""
        return self.lua_json("""
local out = {}
for _, t in pairs({'transport-belt', 'underground-belt', 'splitter'}) do
  out[t] = {}
  for n, p in pairs(prototypes.get_entity_filtered{{filter = 'type', type = t}}) do
    if not p.hidden then out[t][n] = p.belt_speed end
  end
end
rcon.print(helpers.table_to_json(out))""")

    def test_M36_every_game_belt_has_one_underground_and_one_splitter_at_its_speed(self):
        """M36: for each transport belt the game has, the game has exactly one underground and one
        splitter at its belt speed, and they are the ones ``tier_mate`` names."""
        g = self.game_belts()
        self.assertGreaterEqual(len(g["transport-belt"]), 3, g)
        for belt, speed in g["transport-belt"].items():
            for word, kind in (("underground", "underground-belt"), ("splitter", "splitter")):
                at = [n for n, s in g[kind].items() if s == speed]
                self.assertEqual(len(at), 1, (belt, kind, at))
                self.assertEqual(self.cat.tier_mate(belt, word), at[0], (belt, word))

    def test_M36_a_pasted_literal_of_mates_stands_at_one_speed_and_pairs(self):
        """M36: a Literal writing ``$belt``, ``$belt.underground`` (in and out) and
        ``$belt.splitter``, pasted for each tier the game has, stands in the game as entities of
        those types at the belt's speed, the two undergrounds each other's neighbours."""
        tiers = sorted(self.game_belts()["transport-belt"])
        ent = ("$belt 0,3 N\n$belt.underground 0,2 N ug=in\n$belt.underground 0,-2 N ug=out\n"
               "$belt.splitter 2,0 N\n")
        lines = ['module Cell<belt> box (0, -2) (2, 3) {',
                 '  c = Literal<file="cell.ent", belt=$belt> @(0, 0)', '}']
        for k, b in enumerate(tiers):
            lines.append(f"t{k} = Cell<belt={b}> @({6 * k}, 400)")
        des = self.design("m36", "\n".join(lines) + "\n", {"cell.ent": ent})
        self.paste(des.layout, "m36")
        got = self.lua_json(f"""
local s = game.get_surface('lab')
local out = {{}}
for _, e in pairs(s.find_entities_filtered{{area = {{{{-2, 395}}, {{{6 * len(tiers) + 2}, 405}}}}}}) do
  local nb = nil
  if e.type == 'underground-belt' and e.underground_belt_neighbour then
    nb = e.underground_belt_neighbour.position.y
  end
  out[#out + 1] = {{x = e.position.x, y = e.position.y, name = e.name, type = e.type,
                   speed = e.prototype.belt_speed, nb = nb}}
end
rcon.print(helpers.table_to_json(out))""")
        for k, b in enumerate(tiers):
            mine = [r for r in got if 6 * k - 1 <= r["x"] < 6 * k + 4]
            self.assertEqual(sorted(r["type"] for r in mine),
                             ["splitter", "transport-belt", "underground-belt",
                              "underground-belt"], (b, mine))
            self.assertEqual({r["speed"] for r in mine}, {self.cat.entity(b)["belt_speed"]}, b)
            ug = sorted((r for r in mine if r["type"] == "underground-belt"), key=lambda r: r["y"])
            self.assertEqual([r["nb"] for r in ug], [ug[1]["y"], ug[0]["y"]], (b, ug))

    # -- M38: modules as item requests -------------------------------------------------------

    M38 = [  # (module name, Literal line, modules written, the game's slot names)
        ("A2", 'Literal<file="ents/crafter.ent", entity=assembling-machine-2, recipe=iron-gear-wheel>',
         "[speed-module * 2]", ["speed-module", "speed-module"]),
        ("A3", 'Literal<file="ents/crafter.ent", entity=assembling-machine-3, recipe=iron-gear-wheel>',
         "[productivity-module * 2, speed-module * 2]",
         ["productivity-module", "productivity-module", "speed-module", "speed-module"]),
        ("F", 'Literal<file="ents/single.ent", entity=electric-furnace>',
         "[speed-module, efficiency-module]", ["speed-module", "efficiency-module"]),
        ("L", 'Literal<file="ents/single.ent", entity=lab>',
         "[speed-module * 2]", ["speed-module", "speed-module"]),
        ("D", 'Literal<file="ents/drill.ent", entity=electric-mining-drill, item=iron-ore>',
         "[efficiency-module * 3]", ["efficiency-module"] * 3),
    ]

    def ground(self, y):
        """The chunks around row ``y`` generated (a real map's ground under a paste) and iron ore
        pasted under the drill of :meth:`m38_design`."""
        k = [m for m, *_ in self.M38].index("D")
        self.game.lua(f"""
local s = game.get_surface('lab')
for cx = -1, 2 do s.request_to_generate_chunks({{cx * 32 + 16, {y}}}, 0) end
s.force_generate_chunk_requests()
for dx = -1, 1 do for dy = -1, 1 do
  s.create_entity{{name = 'iron-ore', amount = 10000, position = {{{6 * k} + dx + 0.5, {y} + dy + 0.5}}}}
end end
rcon.print('ok')""")

    def m38_design(self, y):
        self.ground(y)
        lines = []
        for k, (m, lit, mods, _want) in enumerate(self.M38):
            lines += [f"module {m} box (-1, -1) (1, 1) {{", f"  m = {lit} @(0, 0)",
                      f"  set m: modules = {mods}", "}", f"x{m} = {m} @({6 * k}, {y})"]
        return self.design(f"m38-{y}", "\n".join(lines) + "\n")

    def test_M38_a_free_paste_puts_the_modules_in_their_slots(self):
        """M38: assembler 2 and 3, electric furnace, lab and electric mining drill, pasted free,
        hold the modules ``modules = [...]`` names, in slot order."""
        des = self.m38_design(500)
        self.paste(des.layout, "m38")
        got = self.lua_json("""
local s = game.get_surface('lab')
local out = {}
for _, e in pairs(s.find_entities_filtered{area = {{-3, 497}, {40, 503}}, type = 'resource', invert = true}) do
  local inv = e.get_module_inventory()
  local slots = {}
  if inv then for i = 1, #inv do
    slots[i] = inv[i].valid_for_read and inv[i].name or ''
  end end
  out[#out + 1] = {x = e.position.x, name = e.name, slots = slots}
end
rcon.print(helpers.table_to_json(out))""")
        for k, (m, _lit, _mods, want) in enumerate(self.M38):
            row = [r for r in got if 6 * k - 2 <= r["x"] <= 6 * k + 2]
            self.assertEqual(len(row), 1, (m, got))
            self.assertEqual(row[0]["slots"], want, (m, row[0]["name"]))

    def test_M38_a_ghost_paste_carries_the_item_requests(self):
        """M38: the same entities pasted as ghosts carry the modules as the ghost's item requests
        into the module inventory, one slot each, as the toolkit wrote them."""
        des = self.m38_design(520)
        self.paste(des.layout, "m38g", ghosts=True)
        got = self.lua_json("""
local s = game.get_surface('lab')
local out = {}
for _, e in pairs(s.find_entities_filtered{area = {{-3, 517}, {40, 523}}, type = 'entity-ghost'}) do
  local plan = {}
  for _, req in pairs(e.insert_plan or {}) do
    local n = type(req.id.name) == 'string' and req.id.name or req.id.name.name
    for _, at in pairs(req.items.in_inventory or {}) do
      plan[#plan + 1] = {n, at.inventory, at.stack}
    end
  end
  out[#out + 1] = {x = e.position.x, name = e.ghost_name, plan = plan}
end
rcon.print(helpers.table_to_json(out))""")
        for k, (m, _lit, _mods, want) in enumerate(self.M38):
            row = [r for r in got if 6 * k - 2 <= r["x"] <= 6 * k + 2]
            self.assertEqual(len(row), 1, (m, got))
            inv = self.cat.module_inventory(row[0]["name"])
            self.assertEqual(sorted(tuple(p) for p in row[0]["plan"]),
                             sorted((n, inv, i) for i, n in enumerate(want)), m)

    def test_X10_R2_a_ghost_paste_onto_ungenerated_ground_pastes_its_ghosts(self):
        """X10, R2: a forced ghost paste of an assembler onto ground the game has not generated
        (row 5000) pastes its ghost: the paste asks the game for the chunks under it, as a free
        paste does (fix pass 28; before, it pasted nothing and said nothing). The result names no
        fault. Not forced, see tests/test_game_live_p35.py."""
        des = self.design("x10-silent", 'module A box (-1, -1) (1, 1) {\n'
                          '  m = Literal<file="ents/crafter.ent", entity=assembling-machine-2, '
                          'recipe=iron-gear-wheel> @(0, 0)\n}\nx = A @(0, 5000)\n')
        from fk.game import write as gwrite
        gen = self.game.lua("rcon.print(tostring(game.get_surface('lab')"
                            ".is_chunk_generated({0, 156})))").strip()
        self.assertEqual(gen, "false", "the ground at row 5000 must start ungenerated")
        ch = gwrite.paste(self.game, des.layout, (0, 0, 0), name="x10s", ghosts=True,
                          forced=True, catalog=self.cat)
        got = self.lua_json("local out = {} for _, e in pairs(game.get_surface('lab')"
                            ".find_entities_filtered{area = {{-3, 4997}, {3, 5003}}}) do "
                            "out[#out + 1] = {e.type, e.ghost_name or e.name} end "
                            "rcon.print(helpers.table_to_json(out))")
        self.assertEqual(got, [["entity-ghost", "assembling-machine-2"]])
        self.assertEqual([f for f in ch.findings if not f.warning], [], ch.lines)

    # -- M39: fluid-box ports ----------------------------------------------------------------

    M39 = [("chemical-plant", "sulfuric-acid", 3), ("oil-refinery", "advanced-oil-processing", 5),
           ("assembling-machine-3", "electric-engine-unit", 3)]

    def proto_boxes(self, name):
        """[(index, flow, base direction, [offset at N, E, S, W])] of the game's prototype boxes
        with one normal pipe connection."""
        rows = self.lua_json(f"""
local out = {{}}
for _, b in pairs(prototypes.entity['{name}'].fluidbox_prototypes) do
  local cs = {{}}
  for _, pc in pairs(b.pipe_connections) do
    if pc.connection_type == 'normal' then cs[#cs + 1] = pc end
  end
  if #cs == 1 then
    out[#out + 1] = {{b.index, cs[1].flow_direction, cs[1].direction, cs[1].positions}}
  end
end
rcon.print(helpers.table_to_json(out))""")
        return [(i, f, d, [(p["x"], p["y"]) for p in ps]) for i, f, d, ps in rows]

    def test_M39_a_fluid_box_port_stands_at_the_games_pipe_connection_at_four_turns(self):
        """M39, G9: for a chemical plant (sulfuric acid), an oil refinery (advanced oil
        processing) and an assembling machine 3 (electric engine unit), at turns 0-3, ``port pN:
        in|out @m.fluidN`` is the cell and side of the game's connection of prototype box N for
        the entity as the game placed it; every box the recipe fills has that connection on the
        built entity."""
        y = 600
        for name, recipe, half in self.M39:
            boxes = self.proto_boxes(name)
            self.assertTrue(boxes, name)
            mod = "M" + name.replace("-", "")
            lines = [f"module {mod} box (-{half - 1}, -{half - 1}) ({half - 1}, {half - 1}) {{",
                     f'  m = Literal<file="ents/crafter.ent", entity={name}, recipe={recipe}> @(0, 0)']
            for i, flow, _d, _ps in boxes:
                lines.append(f"  port p{i}: {'in' if flow == 'input' else 'out'} @m.fluid{i}")
            lines.append("}")
            for r in range(4):
                lines.append(f"x{r} = {mod} @({8 * r}, {y}, rot {r})")
            des = self.design(f"m39-{name}", "\n".join(lines) + "\n")
            self.paste(des.layout, f"m39-{name}")
            got = self.lua_json(f"""
local s = game.get_surface('lab')
local out = {{}}
for _, e in pairs(s.find_entities_filtered{{area = {{{{-4, {y - 4}}}, {{40, {y + 4}}}}}, name = '{name}'}}) do
  local cs = {{}}
  for i = 1, e.fluids_count do
    for _, pc in pairs(e.get_fluid_box_pipe_connections(i)) do
      if pc.connection_type == 'normal' then
        cs[#cs + 1] = {{pc.position.x, pc.position.y, pc.target_position.x, pc.target_position.y}}
      end
    end
  end
  out[#out + 1] = {{x = e.position.x, y = e.position.y, d = e.direction, cs = cs}}
end
rcon.print(helpers.table_to_json(out))""")
            self.assertEqual(len(got), 4, (name, got))
            for r in range(4):
                e = [g for g in got if 8 * r - 3 <= g["x"] <= 8 * r + 3]
                self.assertEqual(len(e), 1, (name, r))
                e = e[0]
                self.assertEqual(e["d"], 4 * r, (name, r))
                live = set()
                for px, py, tx, ty in e["cs"]:
                    side = {(0, -1): "n", (1, 0): "e", (0, 1): "s", (-1, 0): "w"}[
                        (int(round(tx - px)), int(round(ty - py)))]
                    live.add(((math.floor(px), math.floor(py)), side))
                for i, _flow, d, ps in boxes:
                    ox, oy = ps[r]
                    game_at = ((math.floor(e["x"] + ox), math.floor(e["y"] + oy)),
                               SIDE[(d + 4 * r) % 16])
                    port = des.ports[f"x{r}.p{i}"]
                    mine = port.edge.in_(des.root).at(des.root)
                    self.assertEqual((tuple(mine[0]), mine[1]), game_at, (name, r, i))
                    if port.items:
                        self.assertIn(game_at, live, (name, r, i, sorted(live)))

    # -- Y15, Y16: copper wires after a write ------------------------------------------------

    def copper(self, box):
        """{frozenset((cell, cell))} of the copper wires between poles standing in ``box``."""
        x0, y0, x1, y1 = box
        rows = self.lua_json(f"""
local s = game.get_surface('lab')
local out = {{}}
for _, p in pairs(s.find_entities_filtered{{area = {{{{{x0}, {y0}}}, {{{x1 + 1}, {y1 + 1}}}}}, type = 'electric-pole'}}) do
  local c = p.get_wire_connector(defines.wire_connector_id.pole_copper, false)
  if c then for _, cn in pairs(c.connections) do
    local o = cn.target.owner
    out[#out + 1] = {{p.position.x, p.position.y, o.position.x, o.position.y, o.type}}
  end end
end
rcon.print(helpers.table_to_json(out))""")
        return {frozenset(((math.floor(a), math.floor(b)), (math.floor(c), math.floor(d))))
                for a, b, c, d, _t in rows}

    def wires_wanted(self, lay):
        cells = {k: tuple(lay.xy(e)) for k, e in lay.entities.items()}
        return {frozenset((cells[w.a], cells[w.b])) for w in lay.wires if w.colour == "copper"}

    def test_Y15_the_same_save_and_the_same_paste_give_the_same_wires(self):
        """Y15, K11: from one save state, a paste of three poles gives the layout's wires; time
        running changes none; the save loaded again and the same paste give the same wires."""
        lay = pole_layout("y15", (0, 4, 8), 700)
        want = self.wires_wanted(lay)
        self.assertEqual(len(want), 2)
        box = (-2, 698, 10, 702)
        self.game.save("y15")
        self.paste(lay, "y15")
        first = self.copper(box)
        self.assertEqual(first, want)
        self.game.run_to(self.game.tick() + 600)
        self.assertEqual(self.copper(box), first)                   # nothing reacts
        self.game.load("y15")
        self.assertEqual(self.copper(box), set())
        self.paste(lay, "y15")
        self.assertEqual(self.copper(box), first)

    def test_Y16_a_pole_that_dies_and_is_rebuilt_from_its_ghost_keeps_its_wires(self):
        """Y16: the middle of three pasted poles dies; its ghost is revived (as a robot constructs
        it) with no write; the wires are the layout's again."""
        lay = pole_layout("y16a", (0, 4, 8), 720)
        want = self.wires_wanted(lay)
        box = (-2, 718, 10, 722)
        self.paste(lay, "y16a")
        self.assertEqual(self.copper(box), want)
        out = self.game.lua("""
local s = game.get_surface('lab')
local p = s.find_entity('medium-electric-pole', {4.5, 720.5})
p.die()
local g = s.find_entity('entity-ghost', {4.5, 720.5})
if not g then rcon.print('no ghost') return end
local _, e = g.revive()
rcon.print(e and 'revived' or 'not revived')""").strip()
        self.assertEqual(out, "revived")
        self.assertEqual(self.copper(box), want)

    def test_Y16_a_pole_lost_with_no_ghost_is_pasted_again_by_the_same_paste_with_its_wires(self):
        """Y16: the middle of three pasted poles is destroyed with no ghost; the same paste pastes
        it again, with each of its layout wires."""
        lay = pole_layout("y16b", (0, 4, 8), 740)
        want = self.wires_wanted(lay)
        box = (-2, 738, 10, 742)
        self.paste(lay, "y16b")
        self.game.lua("""
local s = game.get_surface('lab')
s.find_entity('medium-electric-pole', {4.5, 740.5}).destroy()
rcon.print('ok')""")
        self.paste(lay, "y16b")
        got = self.copper(box)
        mid = (4, 740)
        self.assertEqual({w for w in got if mid in w}, {w for w in want if mid in w})

    def test_Y13_Y16_after_the_pole_is_pasted_again_the_wires_are_the_layouts_only(self):
        """Y13, Y16: after the pole lost with no ghost is pasted again, the game's copper wires are
        the layout's, no more: the game joined its neighbours when it was destroyed, and the
        paste cuts that wire (fix pass 28), saying so."""
        lay = pole_layout("y16c", (0, 4, 8), 760)
        want = self.wires_wanted(lay)
        box = (-2, 758, 10, 762)
        self.paste(lay, "y16c")
        self.game.lua("""
local s = game.get_surface('lab')
s.find_entity('medium-electric-pole', {4.5, 760.5}).destroy()
rcon.print('ok')""")
        joined = self.copper(box)
        ch = self.paste(lay, "y16c")
        self.assertEqual(self.copper(box), want)
        self.assertTrue(joined - want, "the game joins the neighbours of a destroyed pole")
        self.assertEqual(len([c for c in ch.changed if c[2] == "copper-wire"]),
                         len(joined - want))

    # -- Z1, Z2: a terrain file read from the game (tests pass 26) -------------------------------

    def ground_state(self, far):
        """(generated chunks, entities in the read box, the far chunk generated, tick)."""
        got = self.lua_json(f"""
local s = game.get_surface('lab')
local n = 0
for _ in s.get_chunks() do n = n + 1 end
local e = #s.find_entities_filtered{{area = {{{{1600, 1600}}, {{1632, 1632}}}}}}
rcon.print(helpers.table_to_json({{n, e, s.is_chunk_generated({{{far[0] // 32}, {far[1] // 32}}})}}))""")
        return tuple(got) + (self.game.tick(),)

    def test_Z1_Z2_a_terrain_read_gives_the_ground_in_cells_and_changes_nothing(self):
        """Z2: an area in, a terrain file out; the game's chunks, entities and tick are the same
        after, and a chunk not generated stays so, its cells listed as ungenerated (Z1). Every
        position is a whole cell (Z1, G1)."""
        from fk.terrain import dumps, loads
        from fk.terrain.read import read_terrain
        far = (64000, 64000)
        self.game.lua("""
local s = game.get_surface('lab')
s.request_to_generate_chunks({1616, 1616}, 0)
s.force_generate_chunk_requests()
s.set_tiles({{name = 'water', position = {1601, 1601}}, {name = 'water', position = {1602, 1601}}})
s.create_entity{name = 'tree-01', position = {1605.5, 1605.5}}
s.create_entity{name = 'iron-ore', position = {1607.5, 1607.5}, amount = 500}
rcon.print('ok')""")
        before = self.ground_state(far)
        self.assertFalse(before[2], "the far chunk must start ungenerated")
        t = read_terrain(self.game, (1600, 1600, 1610, 1610), surface="lab")
        u = read_terrain(self.game, (far[0], far[1], far[0] + 3, far[1] + 3), surface="lab")
        self.assertEqual(self.ground_state(far), before)                     # Z2
        self.assertEqual(t.box, (1600, 1600, 1610, 1610))
        self.assertEqual(t.blocked.get("water"), frozenset({(1601, 1601), (1602, 1601)}))
        self.assertIn((1605, 1605), t.trees)
        self.assertEqual(t.resources.get("iron-ore"), {(1607, 1607): 500})
        self.assertEqual(t.ungenerated, frozenset())
        self.assertEqual(u.ungenerated, frozenset((x, y) for x in range(far[0], far[0] + 4)
                                                  for y in range(far[1], far[1] + 4)))  # Z1
        for terr in (t, u):
            self.assertEqual(loads(dumps(terr)), terr)                       # Z3
            self.assertNotRegex(dumps(terr), r"\d\.\d")                      # Z1 G1: whole cells


if __name__ == "__main__":
    unittest.main()

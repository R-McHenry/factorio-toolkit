"""X23: what a play's look, a reading and the ground of an area take comes straight from the
game's memory, and is what Lua gives.

The offline tests hold ``fk.planner.glance`` with a stand-in for the memory. ``Live`` reads a real
headless game both ways: skipped unless env ``FK_FACTORIO`` names the game's executable and
``FK_LIVE=1`` (on Windows with the symbols shipped beside it, on Linux a build that has a table);
one server for the class, about 40 s. For a new Linux build this is the comparison to make.
"""
import contextlib
import dataclasses
import json
import os
import shutil
import struct
import sys
import tempfile
import unittest
from unittest import mock

from fk.game import memory, memory_linux, memory_map, memory_orders as orders
from fk.game.reading import Seen
from fk.planner import conditions as C, glance, play as pplay, record as R
from fk.planner.plan import parse
from tests._fake_planner import FakePlanner

EXE = os.environ.get("FK_FACTORIO")
READS = os.name == "nt" or sys.platform.startswith("linux")
LIVE = READS and os.environ.get("FK_LIVE") == "1" and bool(EXE) and os.path.exists(EXE or "")


def flat(r) -> tuple:
    """All a reading says, to compare."""
    lay = r.layout
    return (r.area, r.tick, r.surface, sorted(r.skipped), lay.wires, list(r.seen.items()),
            [(k, e.name, lay.xy(e), lay.dir(e), e.attrs) for k, e in lay.entities.items()])


class StandIn(memory.Memory):
    """A memory that answers what it is told to."""

    def __init__(self, game, fail=None):
        self.pid, self.game, self.fail, self.asked = 4, game, fail, []

    @contextlib.contextmanager
    def look(self):
        self.tick = self.game.now
        yield self

    def close(self):
        pass

    def made_used(self, surface, force):
        self.asked.append("flow")
        if self.fail:
            raise self.fail
        return {"iron-plate": 70}, {"iron-ore": 71}

    def networks(self, surface, force):
        self.asked.append("nets")
        return {"iron-plate": 5}, (1, 2), (3, 4)

    def research(self, force):
        return "logistics", 0.5, ("automation",)

    def kills_lost(self, surface, force):
        return {"small-biter": 3}, {"land-mine": 1}


class GlanceTest(unittest.TestCase):
    def game(self, fail=None, **kw):
        g = FakePlanner(**kw)
        self.addCleanup(g.cleanup)
        g.pid = 4
        mem = memory._OPEN[4] = StandIn(g, fail)
        self.addCleanup(memory._OPEN.pop, 4, None)
        return g, mem

    def orders(self, **answers):
        """``fk.game.memory_orders`` gives ``answers``, {function: what it gives or raises}."""
        for name, got in answers.items():
            how = {"side_effect": got} if isinstance(got, Exception) else {"return_value": got}
            p = mock.patch.object(orders, name, **how)
            p.start()
            self.addCleanup(p.stop)

    def holds(self, g, text):
        p = pplay.Play(parse("[ when " + text + "\n stop \"x\" ]\n"), 0)
        cond = C.parse_cond(text.split())[0]
        return C.holds(cond, pplay._look_of(g, p, glance.of(g)))[0]

    @unittest.skipUnless(READS, "a game's memory is read on Windows and Linux")
    def test_X23_a_look_reads_what_its_conditions_ask_and_makes_no_call_to_the_game(self):
        g, mem = self.game()
        self.orders(labs={}, unarmed={"gun-turret": 2}, counted={"inserter": 3, "concrete": 4})
        self.assertTrue(self.holds(g, "made iron-plate >= 70 and used iron-ore >= 71"))
        self.assertEqual((mem.asked, g.sent), (["flow"], []))
        self.assertTrue(self.holds(g, "have iron-plate >= 5 and robots logistic idle >= 4"))
        self.assertEqual((mem.asked, g.sent), (["flow", "nets"], []))
        self.assertTrue(self.holds(g, "research automation and alert kills >= 3"))
        self.assertFalse(self.holds(g, "alert no-research or alert lost >= 2"))
        self.assertTrue(self.holds(g, "ghosts inserter <= 3 and ghosts == 7 and alert no-ammo"))
        self.assertEqual(g.sent, [])

    @unittest.skipUnless(READS, "a game's memory is read on Windows and Linux")
    def test_X23_K34_what_is_owed_and_what_waits_make_no_call_to_the_game(self):
        g, _mem = self.game()
        self.orders(waiting=WAITS, places=PLACES, requests={"iron-plate": 1})
        # 5 held, less the two of the ghost's belts, the upgrade's one and the one asked for
        self.assertTrue(self.holds(g, "free iron-plate == 1"))
        self.assertTrue(self.holds(g, "alert no-robots inserter == 1 and alert out-of-reach == 1"))
        self.assertTrue(self.holds(g, "alert no-material inserter == 2"))
        self.assertEqual((g.sent, g.samples), ([], []))

    @unittest.skipUnless(READS, "a game's memory is read on Windows and Linux")
    def test_X23_ghosts_that_do_not_read_are_a_samples(self):
        g, _mem = self.game(ghosts=lambda t: {"inserter": 8})
        self.orders(counted=memory.Unreadable("no list at 0x20"))
        self.assertTrue(self.holds(g, "ghosts inserter == 8"))
        self.assertEqual((len(g.samples), memory.why_not(g)), (1, "no list at 0x20"))

    @unittest.skipUnless(READS, "a game's memory is read on Windows and Linux")
    def test_X23_K25_what_memory_does_not_hold_is_one_sample(self):
        g, _mem = self.game(alerts=lambda t: {"damaged": {"land-mine": 2}})
        self.assertTrue(self.holds(g, "alert damaged >= 2 and alert damaged land-mine >= 1"))
        self.assertEqual(len(g.samples), 1)

    @unittest.skipUnless(READS, "a game's memory is read on Windows and Linux")
    def test_X23_a_read_that_fails_is_a_sample_and_the_play_says_why(self):
        g, _mem = self.game(memory.Unreadable("no list at 0x10"), made=lambda t: {"iron-plate": 9})
        self.assertTrue(self.holds(g, "made iron-plate == 9"))
        self.assertIsNone(memory.of(g))
        self.assertEqual(memory.why_not(g), "no list at 0x10")
        said = []
        pplay.play("end 1m\n[ when made iron-plate >= 9\n  warn ok ]\n", g, resume=False,
                   echo=said.append)
        self.assertEqual(len([x for x in said if "through Lua" in x and "no list at 0x10" in x]), 1)

    @unittest.skipUnless(READS, "a game's memory is read on Windows and Linux")
    def test_X23_figures_that_are_not_the_games_own_send_the_play_to_lua(self):
        g, _mem = self.game(made=lambda t: {"iron-plate": 9})
        said = []
        pplay.play("end 1m\n[ when made iron-plate >= 70\n  warn wrong ]\n", g, resume=False,
                   echo=said.append)
        self.assertNotIn("warning: wrong", said)
        self.assertTrue([x for x in said if "made iron-plate is 70 in memory and 9" in x], said)

    def test_X23_a_game_with_no_process_here_is_read_through_lua(self):
        g = FakePlanner(made=lambda t: {"iron-plate": 9})
        self.addCleanup(g.cleanup)
        self.assertIsNone(memory.of(g))
        self.assertIsInstance(glance.of(g), R.IntervalRow)


#: a ghost each network covers, one only the network without a free robot does, one none does
WAITS = orders.Waiting(
    ghosts=[(False, "belt", "normal", 256, 256), (False, "inserter", "normal", 2560, 0),
            (False, "inserter", "rare", 90000, 0)],
    others=[("chest", 512, 512)], into=[("belt-2", "normal")], asked={"module": 2},
    areas=((False, [(0, 0, 2560, 2560)]), (True, [(0, 0, 1024, 1024), (4096, 0, 5120, 512)])))
PLACES = {(False, "belt"): (("iron-plate", 2),), (False, "belt-2"): (("iron-plate", 1),),
          (False, "inserter"): (("inserter", 1), ("arm", 1))}


class Bytes:
    """A process that is a few bytes: ``put`` writes 8 at a time, whatever was not put is not
    there to read."""

    def __new__(cls, kind=memory._Process):
        class Of(kind):
            def __init__(self):
                self.base, self.held, self._pages, self.copies = 0, {}, {}, 0

            def put(self, at, *words):
                for i, w in enumerate(words):
                    self.held[at + 8 * i] = struct.pack("<Q", w)

            def read(self, at, n):
                try:
                    self.copies += 1
                    a, end = at & ~7, at + n
                    b = b"".join(self.held[k] for k in range(a, end, 8))
                    return b[at - a:end - a]
                except KeyError:
                    raise memory.Unreadable(f"nothing to read at {at:#x}") from None

            def gather(self, places, n):
                b = b"".join([self.read(a, n) for a in places])
                self.copies -= len(places) - 1
                return b
        return Of()


class OrdersTest(unittest.TestCase):
    """``fk.game.memory_orders`` on a few bytes, and the counts it makes."""

    def lists(self, *nodes):
        """A game with one list of ``nodes`` at 0x100, and what a look at it gives."""
        m = mock.Mock(p=Bytes(), last={}, at={"OrderList.listSize": 0, "OrderList.data": 8,
                                              "OrderHook.next": 8})
        self.link(m, *nodes)
        return m

    def link(self, m, *nodes):
        ring = [0x108, *nodes, 0x108]
        m.p.put(0x100, len(nodes))
        for a, b in zip(ring, ring[1:]):
            m.p.put(a + 8, b, a * 16)

    def test_X23_a_list_is_followed_as_it_changes(self):
        every = [0x1000 + 0x40 * i for i in range(40)]
        m = self.lists(*every)
        first = orders._listed(m, 0x100, 16)
        self.assertEqual(list(first), every)
        self.assertEqual(first[every[3]], struct.pack("<QQ", every[4], every[3] * 16))
        m.p.copies = 0
        self.assertIs(orders._listed(m, 0x100, 16), first)
        self.assertEqual(m.p.copies, 3)         # its length, its first, and all of it at once
        for now in (every[1:], every[:5] + every[9:], every[:7] + [0x9000, 0x9040] + every[7:],
                    every[20:] + every[:20], every[::-1], [0x9000], every + [0x9000]):
            self.link(m, *now)
            self.assertEqual(list(orders._listed(m, 0x100, 16)), now)
        self.link(m)
        self.assertEqual(orders._listed(m, 0x100, 16), {})

    def test_X23_what_was_in_a_list_and_is_gone_does_not_matter(self):
        m = self.lists(0x1000, 0x1040, 0x1080)
        orders._listed(m, 0x100)
        self.link(m, 0x1000, 0x1080)
        del m.p.held[0x1048]
        self.assertEqual(list(orders._listed(m, 0x100)), [0x1000, 0x1080])

    def test_X23_a_list_that_is_none_is_no_answer(self):
        for size in 2, 4:
            m = self.lists(0x1000, 0x1040, 0x1080)
            m.p.put(0x100, size)
            with self.assertRaises(memory.Unreadable):
                orders._listed(m, 0x100)

    def test_X23_a_queue_reads_as_each_compiler_keeps_it(self):
        # Windows: blocks of 16 bytes that go round, the first member in the last of four
        p = Bytes()
        p.put(0x100, 0, 0x200, 4, 3, 3)
        p.put(0x200, 0xA000, 0xB000, 0xC000, 0xD000)
        self.assertEqual(p.deque(0x100, 24), [0xD000, 0xA000, 0xB000])
        p.put(0x100, 0, 0x200, 4, 30, 4)        # of 2 bytes each, eight in a block
        self.assertEqual(p.deque(0x100, 2), [0xD00C, 0xD00E, 0xA000, 0xA002])
        # Linux: blocks of 512 bytes, 21 members of 24 bytes in each
        p = Bytes(memory_linux.Process)
        p.put(0x200, 0xA000, 0xB000, 0xC000)
        p.put(0x100, 0x200, 8, 0xA000 + 19 * 24, 0xA000, 0xA1F8, 0x200, 0xC000 + 24, 0xC000,
              0xC1F8, 0x210)
        self.assertEqual(p.deque(0x100, 24), [0xA000 + 19 * 24, 0xA000 + 20 * 24]
                         + [0xB000 + i * 24 for i in range(21)] + [0xC000])
        p.put(0x130, 0xC1F8 + 8)
        with self.assertRaises(memory.Unreadable):
            p.deque(0x100, 24)

    def test_X23_K34_K25_what_waits_is_counted_as_a_sample_counts_it(self):
        self.assertEqual(orders.ghosts(WAITS), {"belt": 1, "inserter": 2})
        self.assertEqual(orders.owed(WAITS, PLACES, {"module": 1, "coal": 4}), {
            "iron-plate": 3, "inserter": 1, "inserter:rare": 1, "module": 3, "coal": 4})
        self.assertEqual(orders.alerts(WAITS, PLACES, {"iron-plate": 1, "arm": 1}), {
            "no-material": {"belt": 1}, "no-robots": {"inserter": 1},
            "out-of-reach": {"inserter": 1}})


class PartsTest(unittest.TestCase):
    def test_X23_X7_a_comparison_asks_the_contents_of_what_it_asks_items_of(self):
        from fk.game import read as gread
        from fk.geom import Node
        from fk.layout import Layout
        lay = Layout(node=Node("l"))
        lay = dataclasses.replace(lay, entities={
            "a": lay.entity("a", "lab", 0, 0, 0, (("items", "speed-module:2"),)),
            "b": lay.entity("b", "iron-chest", 5, 0, 0, ())})
        self.assertEqual(gread.for_compare(lay), {"live": {"lab"}})


class LinuxTableTest(unittest.TestCase):
    """What Linux adds: which build an executable is, and a table made elsewhere."""

    @staticmethod
    def elf(build: bytes) -> bytes:
        note = struct.pack("<III", 4, len(build), 3) + b"GNU\0" + build
        head = b"\x7fELF\2\1\1" + bytes(9) + struct.pack(
            "<HHIQQQIHHHHHH", 3, 0x3E, 1, 0, 64, 0, 0, 64, 56, 1, 64, 0, 0)
        return head + struct.pack("<IIQQQQQQ", 4, 4, 120, 120, 120, len(note), len(note), 4) + note

    def unmapped(self, data: bytes) -> str:
        with tempfile.TemporaryDirectory() as tmp:
            exe = os.path.join(tmp, "factorio")
            with open(exe, "wb") as f:
                f.write(data)
            with self.assertRaises(memory_map.Unmapped) as got:
                memory_map.of(exe)
        return str(got.exception)

    def test_X23_a_linux_build_with_no_table_says_which_there_are(self):
        why = self.unmapped(self.elf(bytes(range(20))))
        self.assertIn("no table for the Linux build 000102030405", why)
        self.assertIn("2.1.28", why)
        self.assertIn("no build id", self.unmapped(self.elf(b"")[:120] + bytes(200)))

    def test_X23_a_linux_table_short_of_a_name_is_none(self):
        with open(memory_map.LINUX, encoding="utf-8") as f:
            known = json.load(f)
        build = known["2.1.28"]["builds"][0]
        self.assertIn("Chunk.tiles", memory_map._linux_layout(build))
        del known["2.1.28"]["table"]["Chunk.tiles"]
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "t.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(known, f)
            with mock.patch.object(memory_map, "LINUX", path), \
                    self.assertRaisesRegex(memory_map.Unmapped, "has no Chunk.tiles"):
                memory_map._linux_layout(build)

    def test_X23_members_are_placed_by_the_linux_compilers_rules(self):
        if os.name != "nt":
            self.skipTest("the symbols are read on Windows")
        from fk.game.itanium import _groups, _own, _put
        sizes = {"u8": 1, "u32": 4, "ptr": 8, "str": 32}
        rows = [(0, None, False, "ptr", "a"), (8, None, False, "u8", "b"),
                (12, None, False, "u32", "c"), (12, None, False, "u8", "or_c"),
                (16, None, False, "str", "d")]
        lots = _groups(rows, sizes.get)
        self.assertEqual([len(g) for g in lots], [1, 1, 2, 1])
        # after a base that ends at 17, its last bytes used again
        got = _put(lots, 17, sizes.get, lambda t: min(sizes[t], 8))
        self.assertEqual(got, ({"a": 24, "b": 32, "c": 36, "or_c": 36, "d": 40}, 72, 8))
        self.assertEqual(_own("Set<A::B,C>::Node"), "Node")
        self.assertEqual(_own("Deque<A::B>"), "Deque<A::B>")


@unittest.skipUnless(LIVE, "a real game: set FK_FACTORIO to factorio.exe and FK_LIVE=1")
class Live(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fk.game.server import game_root
        from fk.planner import game as pgame
        os.makedirs(game_root(), exist_ok=True)
        cls.folder = tempfile.mkdtemp(prefix="test-memory-", dir=game_root())
        cls.game = pgame.start(cls.folder, factorio=EXE)

    @classmethod
    def tearDownClass(cls):
        memory.drop(cls.game.pid)
        cls.game.stop()
        shutil.rmtree(cls.folder, ignore_errors=True)

    def test_X23_every_placeable_entity_reads_as_a_reading_has_it(self):
        from fk.game import read as gread
        g = self.game
        # every kind, each way it can face: standing, as a ghost, and ordered out
        made = int(g.lua("""
local s, f = game.get_surface('lab'), game.forces['lab']
local n, x, y, row = 0, -200, -200, 0
local some = {'coal', 'iron-ore', 'copper-plate', 'speed-module', 'firearm-magazine',
  'construction-robot', 'repair-pack', 'automation-science-pack'}
-- something of each kind it takes in every inventory, on every lane and in the hand
local function hold(e)
  local ok, top = pcall(function() return e.get_max_inventory_index() end)
  for i = 1, ok and top or 0 do
    local iv = e.get_inventory(i)
    for k, item in pairs(some) do
      if iv then iv.insert{name = item, count = k, quality = k % 2 == 0 and 'rare' or 'normal'} end
    end
  end
  local okl, lanes = pcall(function() return e.get_max_transport_line_index() end)
  for i = 1, okl and lanes or 0 do
    e.get_transport_line(i).insert_at_back{name = some[i % 3 + 1], count = 1}
  end
  if e.type == 'inserter' then e.held_stack.set_stack{name = 'coal', count = 1} end
end
s.request_to_generate_chunks({0, 0}, 8) s.force_generate_chunk_requests()
for name, p in pairs(prototypes.entity) do
  if p.items_to_place_this and #p.items_to_place_this > 0 and not name:find('rail') then
    local w = math.max(p.tile_width, p.tile_height) + 1
    for d = 0, 12, 4 do for kind = 1, 3 do
      if x + w > 200 then x = -200 y = y + row row = 0 end
      row = math.max(row, w)
      local a = {name = kind == 2 and 'entity-ghost' or name, position = {x + w / 2, y + w / 2},
        direction = d, force = f}
      if kind == 2 then a.inner_name = name end
      local ok, e = pcall(s.create_entity, a)
      if ok and e then
        n = n + 1
        if kind == 3 then e.order_deconstruction(f) end
        if kind == 1 then hold(e) end
      end
      x = x + w
    end end
  end
end
local ghost = s.create_entity{name = 'entity-ghost', inner_name = 'requester-chest',
  position = {190.5, 210.5}, force = f}
ghost.get_logistic_sections().get_section(1).set_slot(1,
  {value = {type = 'item', name = 'coal', quality = 'rare', comparator = '='}, min = 40})
rcon.print(n)""").strip())
        self.assertGreater(made, 900)
        m = memory.of(g)
        self.assertIsNotNone(m, memory.why_not(g))
        rd = gread.read(g)
        lay = rd.layout
        self.assertIsNotNone(memory.of(g), memory.why_not(g))
        box = (rd.area[0] + 40, rd.area[1] + 3, rd.area[0] + 71, rd.area[1] + 30)
        part = gread.read(g, box)
        with mock.patch.dict(os.environ, FK_MEMORY="0"):
            self.assertEqual(flat(rd), flat(gread.read(g)))
            self.assertEqual(flat(part), flat(gread.read(g, box)))
        self.assertIn((("coal@rare", 40),), {s.requests for s in rd.seen.values()})
        held = {h[0] for s in rd.seen.values() for h in s.holds}
        self.assertLess({"hand", "lane1", "lane8", "chest", "fuel", "crafter_modules",
                         "lab_input", "beacon_modules", "roboport_robot", "turret_ammo"}, held)
        # the parts a view does not use are left out, and nothing else
        bare = gread.read(g, **gread.FOR_LOOK)
        self.assertEqual([(k, bare.layout.xy(e), s.state) for (k, e), s in zip(
            bare.layout.entities.items(), bare.seen.values())],
            [(k, lay.xy(e), s.state) for (k, e), s in zip(lay.entities.items(),
                                                          rd.seen.values())])
        chests = gread.read(g, live=frozenset({"iron-chest"}))
        for k, s in chests.seen.items():
            name = lay.entities[k].name
            self.assertEqual(s, rd.seen[k] if name == "iron-chest" else Seen(state=s.state))
        want = {(tuple(lay.xy(e)), e.name, int(lay.dir(e) or 0), rd.seen[k].state)
                for k, e in lay.entities.items()}
        self.assertEqual({s for *_x, s in want}, {"standing", "ghost", "ordered-out"})
        with m.look():
            ghosts, standing, facing = m.built_cells(g.surface, g.force,
                                                     {(c, n) for c, n, _d, _s in want})
        self.assertEqual(ghosts, {(c, n) for c, n, _d, s in want if s == "ghost"})
        self.assertEqual(standing, {(c, n) for c, n, _d, s in want if s != "ghost"})
        self.assertEqual(facing, {(c, n, d) for c, n, d, s in want if s == "standing"})

    def test_X23_Z2_the_ground_is_what_lua_reads(self):
        from fk.terrain.read import read_terrain
        g = self.game
        g.lua("""
local s = game.surfaces.nauvis
s.request_to_generate_chunks({0, 0}, 3) s.force_generate_chunk_requests()
-- the map has a seed of its own each time: ore may stand where the test puts some
for _, e in pairs(s.find_entities_filtered{type = 'resource', area = {{-31, 52}, {-30, 53}}}) do e.destroy() end
s.create_entity{name = 'cliff', position = {33, 40}, cliff_orientation = 'west-to-south', force = 'neutral'}
s.create_entity{name = 'biter-spawner', position = {50, 50}, force = 'enemy'}
s.create_entity{name = 'big-rock', position = {-20, 50}}
s.create_entity{name = 'tree-01', position = {-24, 52}}
s.create_entity{name = 'iron-ore', position = {-30.5, 52.5}, amount = 321}
s.set_tiles{{name = 'water', position = {-33, 60}}, {name = 'deepwater', position = {-32, 60}}}""")
        for box in ((-70, -70, 90, 90), (34, 38, 60, 61), (-33, 60, -33, 60),
                    (4000, 4000, 4040, 4001)):
            got = read_terrain(g, box, "nauvis")
            with mock.patch.dict(os.environ, FK_MEMORY="0"):
                self.assertEqual(got, read_terrain(g, box, "nauvis"))
            if box[0] == -70:
                self.assertEqual([], [k for k in ("cliffs", "trees", "rocks", "nests", "blocked",
                                                  "properties") if not getattr(got, k)])
                self.assertEqual(got.resources["iron-ore"][-31, 52], 321)
        self.assertEqual(len(got.ungenerated), 82)
        self.assertEqual(memory.why_not(g), "")

    def test_X23_the_figures_are_the_games_own(self):
        g = self.game
        g.lua("""
local s, f = game.get_surface('lab'), game.forces['lab']
local st = f.get_item_production_statistics(s)
st.on_flow('iron-plate', 70) st.on_flow({name = 'iron-plate', quality = 'rare'}, 7)
st.on_flow('uranium-ore', -71)
s.create_entity{name = 'roboport', position = {230, 230}, force = f}.insert('construction-robot')
s.create_entity{name = 'storage-chest', position = {226.5, 230.5}, force = f}.insert{
  name = 'copper-plate', quality = 'epic', count = 12}
f.technologies['mining-productivity-3'].researched = false
f.add_research('mining-productivity-3') f.research_progress = 0.25""")
        g.lua("""local s, f = game.get_surface('lab'), game.forces['lab']
s.create_entity{name = 'wooden-chest', position = {220.5, 230.5}, force = f}.die('enemy')
s.create_entity{name = 'wooden-chest', position = {220.5, 230.5}, force = 'enemy'}.die(f)""")
        g.run_to(g.tick() + 60)
        self.assertIsNotNone(memory.of(g), memory.why_not(g))
        row, got = R.sample(g), glance.of(g)
        self.assertEqual(glance.differs(g, row), "")
        self.assertEqual((row.made["iron-plate"], row.used["uranium-ore"]), (77, 71))
        self.assertEqual(got.stock["copper-plate:epic"], 12)
        self.assertGreater(sum(got.robots), 0)
        self.assertEqual((got.alerts.get("lost"), got.alerts.get("kills")),
                         ({"wooden-chest": 1}, {"wooden-chest": 1}))
        self.assertEqual(got.research[0], "mining-productivity-3")
        self.assertEqual(got.ghosts, row.ghosts)
        self.assertEqual(got.stands.get("roboport"), row.stands["roboport"])

    def test_X23_what_waits_is_what_lua_counts_while_robots_work(self):
        g = self.game
        g.lua("""
local s, f = game.get_surface('lab'), game.forces['lab']
local X, Y = 300, 300
s.request_to_generate_chunks({X, Y}, 4) s.force_generate_chunk_requests()
for _, e in pairs(s.find_entities({{X - 60, Y - 60}, {X + 60, Y + 60}})) do e.destroy() end
local t = {}
for x = -60, 60 do for y = -60, 60 do
  t[#t + 1] = {name = 'grass-1', position = {X + x, Y + y}}
end end
s.set_tiles(t)
local function put(name, x, y, more)
  local d = {name = name, position = {X + x, Y + y}, force = f}
  for k, v in pairs(more or {}) do d[k] = v end
  return s.create_entity(d)
end
put('electric-energy-interface', -6, 0) put('substation', -3, 0)
local port = put('roboport', 0, 0) port.insert{name = 'construction-robot', count = 40}
f.worker_robots_storage_bonus = 3
local chest = put('storage-chest', 4.5, 0.5)
for n, c in pairs{['inserter'] = 30, ['fast-transport-belt'] = 60, ['concrete'] = 60,
    ['speed-module'] = 4, ['assembling-machine-2'] = 3} do chest.insert{name = n, count = c} end
for i = 0, 59 do
  local b = put('transport-belt', -30.5 + i % 30, 10.5 + 2 * math.floor(i / 30))
  if i < 55 then b.order_upgrade{force = f, target = {name = 'fast-transport-belt',
    quality = i % 9 == 0 and 'rare' or 'normal'}} end
end
for i = 0, 24 do put('entity-ghost', -20.5 + i, 16.5, {inner_name = 'inserter',
  quality = i % 6 == 0 and 'uncommon' or 'normal'}) end
for x = 0, 9 do for y = 0, 7 do
  put('tile-ghost', 8.5 + x, 8.5 + y, {inner_name = 'concrete'})
end end
for i = 0, 5 do
  local m = put('entity-ghost', -20.5 + 4 * i, 21.5, {inner_name = 'assembling-machine-2'})
  m.insert_plan = {{id = {name = 'speed-module'},
    items = {in_inventory = {{inventory = 4, stack = 0}, {inventory = 4, stack = 1}}}}}
end
local a = put('assembling-machine-2', 12.5, -10.5)
put('item-request-proxy', 12.5, -10.5, {target = a, modules = {{
  id = {name = 'speed-module', quality = 'rare'},
  items = {in_inventory = {{inventory = 4, stack = 0, count = 1}}}}}})
for i = 0, 2 do
  local c = put('steel-chest', -10.5 + 2 * i, -10.5) c.insert{name = 'iron-ore', count = 900}
  c.order_deconstruction(f)
end
local laid = {}
for x = 0, 5 do for y = 0, 5 do
  laid[#laid + 1] = {name = 'stone-path', position = {X - 20 + x, Y - 20 + y}}
end end
s.set_tiles(laid)
for _, l in pairs(laid) do s.get_tile(l.position).order_deconstruction(f) end
for i = 0, 3 do put('entity-ghost', 56.5, 20.5 + 3 * i, {inner_name = 'iron-chest'}) end
put('iron-chest', 57.5, -40.5).order_deconstruction(f)
put('gun-turret', 20, -20) put('gun-turret', 24, -20).insert{name = 'firearm-magazine', count = 5}
put('entity-ghost', 40.5, 40.5, {inner_name = 'iron-chest', force = 'enemy'})
put('lab', 24.5, -26.5) f.research_queue = {}""")
        self.assertIsNotNone(memory.of(g), memory.why_not(g))
        most = {"ghosts": 0, "down": 0, "up": 0, "tiles": 0}
        seen = {k: 0 for k in glance.MEMORY_ALERTS}
        for _ in range(60):
            row = R.sample(g)
            self.assertEqual(glance.differs(g, row), "", f"at tick {row.tick}")
            m = memory.of(g)
            with m.look():
                self.assertEqual(orders.ghosts(orders.waiting(m, g)), row.ghosts)
                _b, managers, nets = orders._managers(m, g)
                at_work = dict(zip(most, orders._robots(m, managers, nets)))
                at_work["tiles"] = [e for e in at_work["ghosts"] if m.p.u64(e) - m.p.base
                                    == m.at["TileGhost::`vftable'"]]
            most = {k: max(n, len(at_work[k])) for k, n in most.items()}
            seen = {k: seen[k] + len(row.alerts[k]) for k in seen}
            g.run_to(g.tick() + 23)
        # it is a comparison only if robots had each kind of order, and each alert was there
        self.assertTrue(all(most.values()), most)
        self.assertTrue(all(seen[k] for k in ("no-material", "no-robots", "out-of-reach",
                                              "no-ammo", "no-research")), seen)
        g.lua("game.forces['lab'].add_research('mining-productivity-3')")
        self.assertEqual(glance.differs(g, R.sample(g)), "")
        self.assertEqual(dict(glance.of(g).alerts.get("no-research")), {})
        self.assertEqual(memory.why_not(g), "")

    def test_X23_a_game_that_runs_while_it_is_read_is_no_answer(self):
        m = memory.of(self.game)
        with self.assertRaises(memory.Moved):
            with m.look():
                self.game.run_to(self.game.tick() + 5)

    @unittest.skipUnless(os.name == "nt", "on Linux the table comes with fk")
    def test_X23_a_build_with_no_symbols_has_no_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = os.path.join(tmp, "factorio.exe")
            with open(EXE, "rb") as f, open(exe, "wb") as out:
                out.write(f.read(4096))
            with self.assertRaises(memory_map.Unmapped):
                memory_map.derive(exe)


if __name__ == "__main__":
    unittest.main()

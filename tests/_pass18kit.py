"""Designs for the router pass 18 tests (``tests/test_router_pass18_*``, ``tests/test_judge_pass18_*``),
cut down from the corpus pass 17 repros: a processing unit line whose east belt carries red
circuits in on its left lane and units out on its right (chain-puchain's PU cell), and two copper
furnace lines whose plates each ride one lane of their belt into one plate net (bay-ldsbay's CuA
and CuB). Each is written to a temporary folder with its entity lists and elaborated under the
force the corpus states for them (research all: bulk inserters, hand size from research).
"""
import os
import tempfile

from fk.asks import step as asks_step
from fk.design import elaborate

from tests._judgekit import cat

MODS = "[{id: {name: \"productivity-module-2\"}, items: {in_inventory: [{inventory: 4, stack: 0}, {inventory: 4, stack: 1}, {inventory: 4, stack: 2}, {inventory: 4, stack: 3}]}}]"
FMODS = "[{id: {name: \"productivity-module-2\"}, items: {in_inventory: [{inventory: 4, stack: 0}, {inventory: 4, stack: 1}]}}]"
SPEED = "[{id: {name: \"speed-module-2\"}, items: {in_inventory: [{inventory: 1, stack: 0}, {inventory: 1, stack: 1}]}}]"

COMMON = f'''
module Beacon<speed = {SPEED}> box (-1, -1) (1, 1) {{
  c = Literal<file="ents/beacon.ent"> @(0, 0)
  set b: items = $speed
}}
module Crafter<entity = assembling-machine-3, recipe, mods = {MODS}> box (-1, -1) (1, 1) {{
  m = Literal<file="ents/crafter.ent", entity=$entity, recipe=$recipe> @(0, 0)
  set m: items = $mods
  port feed: in @cells box (-1, -1) (1, 1)
  port take: out @cells box (-1, -1) (1, 1)
}}
'''

PU = COMMON + f'''
module FluidAsm<recipe, fluid, mods = {MODS}> box (-1, -1) (1, 1) {{
  m = Literal<file="ents/crafter.ent", entity=assembling-machine-3, recipe=$recipe> @(0, 0)
  set m: items = $mods
  port feed: in @cells box (-1, -1) (1, 1)
  port take: out @cells box (-1, -1) (1, 1)
  port fin: in $fluid @(0, -1, n)
}}
module PUCell<belt = express-transport-belt> box (0, 0) (10, 3) {{
  c = Literal<file="ents/pu_cell.ent", belt=$belt> @(0, 0)
  bc = Beacon @(1, 1)
  u = FluidAsm<recipe=processing-unit, fluid=sulfuric-acid> @(6, 1, rot 3)
  port a_in: in sulfuric-acid @(3, 3, s)
  port a_out: out sulfuric-acid @(3, 0, n)
  port g_in: in electronic-circuit | electronic-circuit @(9, 3, s)
  port g_out: out electronic-circuit | electronic-circuit @(9, 0, n)
  port rp_in: in advanced-circuit | processing-unit @(10, 3, s)
  port rp_out: out advanced-circuit | processing-unit @(10, 0, n)
  net a: a_in -> a_out, u.fin
  net g: g_in -> g_out, u.feed
  net r: rp_in -> rp_out, u.feed
  net p: rp_in, u.take -> rp_out
}}
box (0, 0) (20, 40)
port acid: in sulfuric-acid @(3, 40, s) rate=9/s
port g: in electronic-circuit | electronic-circuit @(9, 40, s) rate=10/s
port r: in advanced-circuit @(14, 40, s) rate=1/s
port chips: out processing-unit @(10, 0, n) rate=0.58/s
pu = Stack<cell=PUCell, n=2, along=a_out> @(0, 34)
net a: acid -> pu[0].a_in
net gr: g -> pu[0].g_in
net rc: r -> pu[0].rp_in
net out: pu[-1].rp_out -> chips
'''

FURN = COMMON + f'''
module FurnCell<plate, ore, belt = express-transport-belt> box (0, 0) (9, 2) {{
  c = Literal<file="ents/furn_cell.ent", belt=$belt> @(0, 0)
  b = Beacon @(1, 1)
  f = Crafter<entity=electric-furnace, recipe=$plate, mods={FMODS}> @(6, 1)
  port ore_in: in $ore | $ore @(3, 2, s)
  port ore_out: out $ore | $ore @(3, 0, n)
  port pl_in: in $plate @(9, 0, n)
  port pl_out: out $plate @(9, 2, s)
  net o: ore_in -> ore_out, f.feed
  net p: pl_in, f.take -> pl_out
}}
box (0, 0) (29, 40)
port ore_a: in copper-ore | copper-ore @(3, 40, s) rate=ORE_A/s
port ore_b: in copper-ore | copper-ore @(13, 40, s) rate=ORE_B/s
port plates: out copper-plate @(27, 40, s) rate=PLATES/s
a = Stack<cell=FurnCell, n=CELLS, plate=copper-plate, ore=copper-ore, along=ore_out> @(0, 30)
b = Stack<cell=FurnCell, n=CELLS, plate=copper-plate, ore=copper-ore, along=ore_out> @(10, 30)
net oa: ore_a -> a[0].ore_in
net ob: ore_b -> b[0].ore_in
net pl: a[0].pl_out, b[0].pl_out -> plates
'''

ENTS = {
    "beacon.ent": "b: beacon 0,0\n",
    "crafter.ent": "m: $entity 0,0 recipe=$recipe\n",
    # red circuits | units up the belt x=10: a long hand takes the red circuits off it, another
    # puts the units back on (an inserter faces the side it picks from)
    "pu_cell.ent": "\n".join([
        "pipe 3,3", "pipe 3,2", "pipe 3,1", "pipe 3,0", "pipe 4,1",
        "$belt 9,3 N", "$belt 9,2 N", "$belt 9,1 N", "$belt 9,0 N",
        "$belt 10,3 N", "$belt 10,2 N", "$belt 10,1 N", "$belt 10,0 N",
        "feed_g: fast-inserter 8,1 E", "feed_r: long-handed-inserter 8,2 E",
        "out: long-handed-inserter 8,0 W"]) + "\n",
    # ore up the west belt, plates down the east one, dropped by a bulk hand on its far lane
    "furn_cell.ent": "\n".join([
        "$belt 3,2 N", "$belt 3,1 N", "$belt 3,0 N", "$belt 9,0 S", "$belt 9,1 S", "$belt 9,2 S",
        "feed: bulk-inserter 4,2 W", "take: bulk-inserter 8,0 W"]) + "\n",
}

_MADE = {}


def made(src):
    """(design, ask table) of ``src`` with ``ENTS`` beside it, once per source."""
    if src not in _MADE:
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "ents"))
            for name, body in ENTS.items():
                with open(os.path.join(d, "ents", name), "w", encoding="utf-8") as f:
                    f.write(body)
            p = os.path.join(d, "t.fk")
            with open(p, "w", encoding="utf-8") as f:
                f.write(src)
            dsn = elaborate(p, catalog=cat())
        _MADE[src] = (dsn, asks_step.asks(dsn, catalog=cat()))
    return _MADE[src]


def furnaces(cells=9, ore_a=16.4, ore_b=16.3, plates=27.8):
    return (FURN.replace("CELLS", str(cells)).replace("ORE_A", str(ore_a))
            .replace("ORE_B", str(ore_b)).replace("PLATES", str(plates)))


def at_round(dsn, table, n):
    """(Routed, Judged) of the corpus's round ``n`` (``fk.corpus.rounds``)."""
    from fk.corpus.rounds import ROUNDS
    from fk.judge import calls as judgecalls
    from fk.router import calls as routercalls
    from fk.router.standing import standing_layout
    options = ROUNDS[n - 1]
    r = routercalls.route(dsn, standing_layout(dsn), table, options=options, catalog=cat())
    j = judgecalls.judge(dsn, r.layout, table, routed=r, options=options, catalog=cat())
    return r, j


def force_all():
    from fk import force
    force.force("all")


def force_clear():
    from fk import force
    force.clear()

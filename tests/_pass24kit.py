"""Designs for the judge pass 24 tests (``tests/test_judge_pass24_*``), cut down from bay-redbay
and bay-ldsbay, whose furnace takes the judge read "can carry 0/s" while the game ran both
layouts within 4% of Lua mode:

- ``SCI``: two iron furnaces and three copper furnaces feed one red science cell's belt, iron on
  its left lane and copper on its right: two nets, one a lane (``fe_in, cu_in: in iron-plate |
  copper-plate``); the gear maker's iron feed asks its full speed (A2), which its one hand
  carries a fraction of, and the copper furnaces make more than the pack makers take;
- ``LINE``: six iron furnaces drop their plates on the far lane of a yellow belt (7.5/s), offering
  more than the lane carries, into an end that asks a little more than the lane.

Each is written to a temporary folder with its entity lists (those of the corpus entries) and
elaborated under research none, as the entries state.
"""
import os
import tempfile

from fk.asks import step as asks_step
from fk.design import elaborate

from tests._judgekit import cat

COMMON = '''
module Beacon<speed = [speed-module-2 * 2]> box (-1, -1) (1, 1) {
  c = Literal<file="ents/beacon.ent"> @(0, 0)
  set b: modules = $speed
}
module Crafter<entity, recipe, mods = [productivity-module-2 * 2]> box (-1, -1) (1, 1) {
  m = Literal<file="ents/crafter.ent", entity=$entity, recipe=$recipe> @(0, 0)
  set m: modules = $mods
  port feed: in @cells box (-1, -1) (1, 1)
  port take: out @cells box (-1, -1) (1, 1)
}
module FurnCell<plate, ore, belt = express-transport-belt> box (0, 0) (9, 2) {
  c = Literal<file="ents/furn_cell.ent", belt=$belt> @(0, 0)
  b = Beacon @(1, 1)
  f = Crafter<entity=electric-furnace, recipe=$plate> @(6, 1)
  port ore_in: in $ore @(3, 2, s)
  port ore_out: out $ore @(3, 0, n)
  port pl_in: in $plate @(9, 0, n)
  port pl_out: out $plate @(9, 2, s)
  net o: ore_in -> ore_out, f.feed
  net p: pl_in, f.take -> pl_out
}
'''

SCI = COMMON + '''
module SciCell<belt = express-transport-belt, mods = [productivity-module-2 * 4]> box (0, 0) (9, 10) {
  c = Literal<file="ents/sci_cell.ent", belt=$belt> @(0, 0)
  b1 = Beacon @(1, 1)
  b2 = Beacon @(1, 5)
  b3 = Beacon @(1, 9)
  p1 = Crafter<entity=assembling-machine-3, recipe=automation-science-pack, mods=$mods> @(6, 1)
  g = Crafter<entity=assembling-machine-3, recipe=iron-gear-wheel, mods=$mods> @(6, 5)
  p2 = Crafter<entity=assembling-machine-3, recipe=automation-science-pack, mods=$mods> @(6, 9)
  port fe_in, cu_in: in iron-plate | copper-plate @(3, 10, s)
  port fe_out, cu_out: out iron-plate | copper-plate @(3, 0, n)
  port r_in: in automation-science-pack @(9, 0, n)
  port r_out: out automation-science-pack @(9, 10, s)
  net fe: fe_in -> fe_out, g.feed
  net cu: cu_in -> cu_out, p1.feed, p2.feed
  net k: g.take -> p1.feed, p2.feed
  net r: r_in, p1.take, p2.take -> r_out
}
box (0, 0) (31, 31)
port fe_in: in iron-ore @(3, 31, s)
port cu_in: in copper-ore @(13, 31, s)
port red: out automation-science-pack @(29, 31, s)
fea = Stack<cell=FurnCell, n=2, plate=iron-plate, ore=iron-ore, along=ore_out> @(0, 20)
cu = Stack<cell=FurnCell, n=3, plate=copper-plate, ore=copper-ore, along=ore_out> @(10, 20)
s1 = Stack<cell=SciCell, n=1, along=fe_out> @(20, 12)
net fe: fe_in -> fea[0].ore_in
net cu_: cu_in -> cu[0].ore_in
net fep: fea[0].pl_out -> s1[0].fe_in
net cup: cu[0].pl_out -> s1[0].cu_in
net out: s1[0].r_out -> red
'''

LINE = COMMON.replace("belt = express-transport-belt", "belt = transport-belt") + '''
box (0, 0) (11, 24)
port ore: in iron-ore @(3, 24, s)
port plates: out iron-plate @(9, 24, s) rate=8/s
fe = Stack<cell=FurnCell, n=6, plate=iron-plate, ore=iron-ore, along=ore_out> @(0, 19)
net o: ore -> fe[0].ore_in
net p: fe[0].pl_out -> plates
'''

ENTS = {
    "beacon.ent": "b: beacon 0,0\n",
    "crafter.ent": "m: $entity 0,0 recipe=$recipe\n",
    # ore (both lanes) up the west belt x=3, plates down the east belt x=9, dropped by a bulk hand
    # on its far lane
    "furn_cell.ent": "\n".join([
        "$belt 3,2 N", "$belt 3,1 N", "$belt 3,0 N", "$belt 9,0 S", "$belt 9,1 S", "$belt 9,2 S",
        "feed: bulk-inserter 4,2 W", "take: bulk-inserter 8,0 W"]) + "\n",
    # iron | copper up the west belt x=3, packs down the east belt x=9; the gear maker hands its
    # gears to the two pack makers by inserters between them
    "sci_cell.ent": "\n".join(
        [f"$belt 3,{y} N" for y in range(10, -1, -1)] + [f"$belt 9,{y} S" for y in range(11)]
        + ["fe_g: bulk-inserter 4,6 W", "cu_p1: bulk-inserter 4,2 W",
           "cu_p2: bulk-inserter 4,10 W", "gear_p1: bulk-inserter 5,3 S",
           "gear_p2: bulk-inserter 5,7 N", "out_p1: bulk-inserter 8,0 W",
           "out_p2: bulk-inserter 8,8 W"]) + "\n",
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


_ROUTED = {}


def at_round(src, n=1):
    """(design, table, Routed, Judged) of ``src`` at the corpus's round ``n``, once per source."""
    if (src, n) not in _ROUTED:
        from fk.corpus.rounds import ROUNDS
        from fk.judge import calls as judgecalls
        from fk.router import calls as routercalls
        from fk.router.standing import standing_layout
        dsn, table = made(src)
        options = ROUNDS[n - 1]
        r = routercalls.route(dsn, standing_layout(dsn), table, options=options, catalog=cat())
        j = judgecalls.judge(dsn, r.layout, table, routed=r, options=options, catalog=cat())
        _ROUTED[(src, n)] = (dsn, table, r, j)
    return _ROUTED[(src, n)]


def force_none():
    from fk import force
    force.force("none")


def force_clear():
    from fk import force
    force.clear()

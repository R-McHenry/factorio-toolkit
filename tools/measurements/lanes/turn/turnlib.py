"""Fixtures and a runner for the turn drop measurement (turn pass, 2026-12-13).

A fixture is a short yellow belt running east from x=0 of its strip, a test inserter dropping
from a chest onto it at a chosen tile (a straight, a turn, the tile before or after a turn), and
optionally upstream traffic on the lane it drops onto, made either by fast inserters metered at
written rates or by the oracle's lane feed (a chest emptied onto the lane as fast as it has room,
topped up each chunk at a written rate: packed runs). The belt ends at an edge port sunk freely.

Nothing in `fk` reads this. It uses the oracle (`fk.oracle.oracle.Oracle`) as a measuring tool:
the oracle starts its own headless game under C:\\fk\\.game, places a layout, supplies and sinks
ports, advances by game ticks and stops the game by its pid on exit. The only Lua sent here is
read-only (lane contents) and one fuel insertion into burner inserters before the first tick.
"""
import json
import os
import sys

sys.path.insert(0, r"C:\fk")
os.environ.setdefault("FK_FACTORIO",
                      r"C:\Program Files (x86)\Steam\steamapps\common\Factorio\bin\x64\factorio.exe")

LANE = 7.5          # yellow belt, items/s a lane
T = 10              # the test column in a strip
TRAFFIC_X = (2, 4, 6)   # where upstream traffic inserters stand (x)

# test positions: (turn, test tile offset, inserter side) -- see fixture()
POSITIONS = ("straight", "turnR_N", "turnR_E", "turnL_S", "turnL_E", "before", "after")


def fixture(k, x0, y0, arm, pos, kind, rates, lane="R"):
    """One fixture with its origin at (x0, y0) (strip 12 tall, 16 wide).

    pos: straight  belt straight east; test tile (T, by), inserter on the lane's far side
         turnR_N   belt turns right (east -> south) at (T, by); inserter north of it
         turnR_E   same turn; inserter east of it
         turnL_S   belt turns left (east -> north) at (T, by); inserter south of it
         turnL_E   same turn; inserter east of it
         before    right turn at (T, by); test tile (T-1, by), inserter on the far side
         after     right turn at (T, by); test tile (T, by+1) (southbound), inserter east
    kind: none | ins (fast inserters upstream, metered at ``rates``) | run (lane feed at rates[0])
    lane: the lane traffic rides (and the straight / before test inserters drop onto): R or L
    -> (entity lines, port lines, net line, case dict)
    """
    by = y0 + 5
    ents, ports, names = [], [], []
    turn = None if pos == "straight" else ("L" if pos.startswith("turnL") else "R")
    # the belt
    last_x = T + 4 if turn is None else T - 1
    for x in range(0, last_x + 1):
        ents.append(f"transport-belt {x0 + x},{by} E")
    if turn == "R":
        for y in range(by, by + 5):
            ents.append(f"transport-belt {x0 + T},{y} S")
        sink = f"@({x0 + T}, {by + 4}, s)"
    elif turn == "L":
        for y in range(by - 4, by + 1):
            ents.append(f"transport-belt {x0 + T},{y} N")
        sink = f"@({x0 + T}, {by - 4}, n)"
    else:
        sink = f"@({x0 + T + 4}, {by}, e)"
    # traffic: inserters north of the belt drop onto its right (south) lane, south ones onto the
    # left (north) lane
    side = -1 if lane == "R" else 1
    pick = "N" if lane == "R" else "S"
    if kind == "ins":
        for j, r in enumerate(rates):
            x = x0 + TRAFFIC_X[j]
            ents.append(f"steel-chest {x},{by + 2 * side}")
            ents.append(f"fast-inserter {x},{by + side} {pick}")
            ports.append(f"port u{k}_{j}: in iron-plate @cells ({x}, {by + 2 * side}) rate={r}/s")
            names.append(f"u{k}_{j}")
    elif kind == "run":
        ports.append(f"port f{k}: in iron-plate @({x0}, {by}, w{lane}) rate={rates[0]}/s")
        names.append(f"f{k}")
    # the test inserter
    if pos in ("straight", "before"):
        tx = x0 + (T if pos == "straight" else T - 1)
        chest, ins, d = (tx, by + 2 * side), (tx, by + side), pick
    elif pos == "turnR_N":
        chest, ins, d = (x0 + T, by - 2), (x0 + T, by - 1), "N"
    elif pos in ("turnR_E", "turnL_E"):
        chest, ins, d = (x0 + T + 2, by), (x0 + T + 1, by), "E"
    elif pos == "turnL_S":
        chest, ins, d = (x0 + T, by + 2), (x0 + T, by + 1), "S"
    elif pos == "after":
        chest, ins, d = (x0 + T + 2, by + 1), (x0 + T + 1, by + 1), "E"
    ents.append(f"steel-chest {chest[0]},{chest[1]}")
    ents.append(f"{arm} {ins[0]},{ins[1]} {d}")
    ports.append(f"port t{k}: in iron-plate @cells ({chest[0]}, {chest[1]})")
    names.append(f"t{k}")
    ports.append(f"port o{k}: out iron-plate {sink} rate=30/s")
    net = f"net n{k}: {', '.join(names)} -> o{k}"
    case = {"k": k, "arm": arm, "pos": pos, "kind": kind, "rates": list(rates), "lane": lane,
            "ins": list(ins), "x0": x0, "y0": y0, "by": by}
    return ents, ports, net, case


def write_design(out, fixtures):
    """fixtures: list of (arm, pos, kind, rates, lane). Places them in a grid of 8 columns."""
    os.makedirs(out, exist_ok=True)
    ents, ports, nets, cases = [], [], [], []
    for k, (arm, pos, kind, rates, lane) in enumerate(fixtures):
        x0, y0 = (k % 8) * 18, (k // 8) * 13
        e, p, n, c = fixture(k, x0, y0, arm, pos, kind, rates, lane)
        ents += e
        ports += p
        nets.append(n)
        cases.append(c)
    with open(os.path.join(out, "fix.ent"), "w") as fh:
        fh.write("\n".join(ents) + "\n")
    with open(os.path.join(out, "design.fk"), "w") as fh:
        fh.write('l = Literal<file="fix.ent"> @(0, 0)\n\n' + "\n".join(ports) + "\n\n"
                 + "\n".join(nets) + "\n")
    with open(os.path.join(out, "cases.json"), "w") as fh:
        json.dump(cases, fh, indent=1)
    return cases


LANES_LUA = """
local s = game.get_surface('oracle')
local out = {}
for _, e in pairs(s.find_entities_filtered{type = 'transport-belt'}) do
  local a = e.get_transport_line(1).get_item_count()
  local b = e.get_transport_line(2).get_item_count()
  if a + b > 0 then
    table.insert(out, string.format('%d,%d,%d,%d,%d', math.floor(e.position.x), math.floor(e.position.y), e.direction, a, b))
  end
end
rcon.print(table.concat(out, ' '))
"""

FUEL_LUA = """
local s = game.get_surface('oracle')
local n = 0
for _, e in pairs(s.find_entities_filtered{name = 'burner-inserter'}) do
  e.get_fuel_inventory().insert{name = 'coal', count = 50}
  n = n + 1
end
rcon.print(n)
"""


def run(design_path, research="none", warm=3600, nwin=6, ticks=3600, layout=None, log=print,
        lanes=False, rates=None, name="turn31"):
    """Place the design's standing layout (or ``layout``), supply every driver (metered where its
    rate is written, else freely; ``rates`` {port: rate} overrides), sink every consumer at its
    written rate, fuel burner inserters, warm up, then measure ``nwin`` windows of ``ticks``.
    -> list of {port: got} per window (and the last lane reading if ``lanes``)."""
    from fk import api
    from fk.oracle.oracle import Oracle, adopt
    from fk.design.model import DRIVER
    api.force(research=research)
    d = api.elaborate(design_path)
    t = api.asks(d)
    lay = layout if layout is not None else api.standing_layout(d, None)
    lay = adopt(d, lay)
    wins, lane_read = [], None
    with Oracle(research=research, name=name) as o:
        log(f"game pid {o.proc.pid if o.proc else '?'} dir {o.dir}")
        p = o.paste(lay, design=d, table=t)
        seen = set()
        for r in t.rows:
            if (r.port, r.role) in seen:
                continue
            seen.add((r.port, r.role))
            if o._lookup(p, r.port, r.role)[0].kind == "none":
                log(f"  unplaced end {r.port}")
                continue
            if r.role == DRIVER:
                o.supply(d, t, r.port, (rates or {}).get(r.port))
            else:
                o.sink(d, t, r.port)
        log(f"burners fuelled: {o._send(FUEL_LUA)}")
        o.advance(warm, warmup=True)
        for w in range(nwin):
            o.advance(ticks)
            m = o.measured(d, t)
            got = {r.port: (r.got if r.got is not None else 0.0) for r in m.rows}
            wins.append(got)
            log(f"w{w + 1} tick {o.tick()} " + json.dumps({k: round(v, 3) for k, v in got.items()}))
        if lanes:
            lane_read = o._send(LANES_LUA)
    return wins, lane_read

"""Fixtures and a runner for the underground side-load measurement (ugside pass, 2026-12-13).

Each fixture: a belt heading north, its left lane carrying iron-plate and its right lane
copper-plate (a design pair port of two lanes at the belt's south end: `a_in` is the left lane,
`b_in` the right; the oracle stands a belt with one in-line chest feeding each lane), running into
the SIDE of an underground belt (transport underground-belt, yellow). Downstream one out port taking both
items (a sushi net, drained freely) is the sink; what reaches it is counted per item.

Nothing in `fk` reads this. It uses the oracle as a measuring tool (it starts its own headless game
under C:\\fk\\.game, places the layout, supplies and sinks ports, advances ticks, stops the game
by its pid). The only Lua sent here is read-only (lane contents with item names).
"""
import json
import os
import sys

sys.path.insert(0, r"C:\fk")
os.environ.setdefault("FK_FACTORIO",
                      r"C:\Program Files (x86)\Steam\steamapps\common\Factorio\bin\x64\factorio.exe")

SUPPLY = 60.0   # items/s a driver port is metered at (a lane takes 7.5): saturating
STEP = 22       # fixtures sit on a diagonal this far apart (>= 12 on both axes)

CASES = ("1_lone_exit_E", "2_lone_exit_W", "3_paired_exit_E", "4_entrance_E", "5_corpus_turn_N")


def fixture(k, name):
    """-> (entity lines, port lines, net lines, case dict). Origin: (6 + k*STEP, 8 + k*STEP);
    (fx, fy) is the underground tile the feeding belt (below it, heading north) runs into."""
    fx, fy = 8 + k * STEP, 8 + k * STEP
    ents, ports, nets = [], [], []
    feed_len = 6
    for y in range(fy + 1, fy + 1 + feed_len):
        ents.append(f"transport-belt {fx},{y} N")
    ports.append(f"port a{k}_in, b{k}_in: in iron-plate | copper-plate @({fx}, {fy + feed_len}, s)")
    watch = []          # tiles to read at the end (downstream belts), as (x, y)
    if name == "1_lone_exit_E":
        ents.append(f"underground-belt {fx},{fy} E ug=out")
        for x in range(fx + 1, fx + 5):
            ents.append(f"transport-belt {x},{fy} E")
        sx, sy, sd = fx + 4, fy, "e"
        watch = [(fx, fy)] + [(x, fy) for x in range(fx + 1, fx + 5)]
    elif name == "2_lone_exit_W":
        ents.append(f"underground-belt {fx},{fy} W ug=out")
        for x in range(fx - 4, fx):
            ents.append(f"transport-belt {x},{fy} W")
        sx, sy, sd = fx - 4, fy, "w"
        watch = [(fx, fy)] + [(x, fy) for x in range(fx - 1, fx - 5, -1)]
    elif name == "3_paired_exit_E":
        ents.append(f"underground-belt {fx - 3},{fy} E ug=in")
        ents.append(f"underground-belt {fx},{fy} E ug=out")
        for x in range(fx + 1, fx + 5):
            ents.append(f"transport-belt {x},{fy} E")
        sx, sy, sd = fx + 4, fy, "e"
        watch = [(fx - 3, fy), (fx, fy)] + [(x, fy) for x in range(fx + 1, fx + 5)]
    elif name == "4_entrance_E":
        ents.append(f"underground-belt {fx},{fy} E ug=in")
        ents.append(f"underground-belt {fx + 3},{fy} E ug=out")
        for x in range(fx + 4, fx + 8):
            ents.append(f"transport-belt {x},{fy} E")
        sx, sy, sd = fx + 7, fy, "e"
        watch = [(fx, fy), (fx + 3, fy)] + [(x, fy) for x in range(fx + 4, fx + 8)]
    elif name == "5_corpus_turn_N":
        ents.append(f"underground-belt {fx},{fy} E ug=out")
        for x in range(fx + 1, fx + 4):
            ents.append(f"transport-belt {x},{fy} E")
        ents.append(f"transport-belt {fx + 4},{fy} N")
        sx, sy, sd = fx + 4, fy, "n"
        watch = [(fx, fy)] + [(x, fy) for x in range(fx + 1, fx + 5)]
    else:
        raise ValueError(name)
    ports.append(f"port o{k}: out iron-plate, copper-plate @({sx}, {sy}, {sd})")
    nets.append(f'net n{k} limited "measurement: both lanes into one sink": a{k}_in, b{k}_in -> o{k}')
    case = {"k": k, "name": name, "fx": fx, "fy": fy, "feed": [fx, fy + 1],
            "watch": [list(w) for w in watch], "sink": [sx, sy, sd]}
    return ents, ports, nets, case


def write_design(out, names=CASES):
    os.makedirs(out, exist_ok=True)
    ents, ports, nets, cases = [], [], [], []
    for k, n in enumerate(names):
        e, p, nn, c = fixture(k, n)
        ents += e
        ports += p
        nets += nn
        cases.append(c)
    with open(os.path.join(out, "fix.ent"), "w") as fh:
        fh.write("\n".join(ents) + "\n")
    with open(os.path.join(out, "design.fk"), "w") as fh:
        fh.write('l = Literal<file="fix.ent"> @(0, 0)\n\n' + "\n".join(ports) + "\n\n"
                 + "\n".join(nets) + "\n")
    with open(os.path.join(out, "cases.json"), "w") as fh:
        json.dump(cases, fh, indent=1)
    return cases


# Read-only: every belt and underground belt with the item names on each of its two lanes
# (line 1 = left looking downstream, line 2 = right).
LANES_LUA = """
local s = game.get_surface('oracle')
local out = {}
local function lane(e, i)
  local parts = {}
  for _, c in pairs(e.get_transport_line(i).get_contents()) do
    table.insert(parts, c.name .. ':' .. c.count)
  end
  if #parts == 0 then return '-' end
  return table.concat(parts, ';')
end
for _, e in pairs(s.find_entities_filtered{type = {'transport-belt', 'underground-belt'}}) do
  local ug = ''
  if e.type == 'underground-belt' then ug = e.belt_to_ground_type end
  table.insert(out, string.format('%d,%d,%d,%s,%s,%s', math.floor(e.position.x), math.floor(e.position.y),
    e.direction, ug, lane(e, 1), lane(e, 2)))
end
rcon.print(table.concat(out, ' '))
"""


def run(design_path, research="none", warm=1800, nwin=4, ticks=1800, log=print, name="ugside"):
    """Place the design, supply every driver freely (no rate written), sink every consumer freely
    by its written rate, warm up, measure ``nwin`` windows of ``ticks``, read the lanes at the end
    -> (windows [{port: got}], lane reading (a string), game version)."""
    from fk import api
    from fk.oracle.oracle import Oracle, adopt
    from fk.design.model import DRIVER
    api.force(research=research)
    d = api.elaborate(design_path)
    t = api.asks(d)
    lay = adopt(d, api.standing_layout(d, None))
    wins, lane_read, version = [], None, None
    with Oracle(research=research, name=name) as o:
        version = getattr(o, "version", None)
        log(f"game pid {o.proc.pid if o.proc else '?'} dir {o.dir} version {version}")
        p = o.paste(lay, design=d, table=t)
        seen = set()
        for r in t.rows:
            if (r.port, r.role) in seen:
                continue
            seen.add((r.port, r.role))
            if o._lookup(p, r.port, r.role)[0].kind == "none":
                log(f"  unplaced end {r.port} {r.role}: {o._lookup(p, r.port, r.role)[0].why}")
                continue
            if r.role == DRIVER:
                o.supply(d, t, r.port, SUPPLY)
            else:
                o.sink(d, t, r.port, float("inf"))
        o.advance(warm, warmup=True)
        for w in range(nwin):
            o.advance(ticks)
            secs = o._window / 60.0
            got = {}
            for r in t.rows:
                if r.role != DRIVER:
                    for c in p.by_port.get((r.port, r.role)) or []:
                        for it in ("iron-plate", "copper-plate"):
                            got[f"{r.port}.{it}"] = got.get(f"{r.port}.{it}", 0.0) + float(c.acc.get(it, 0)) / secs
            m = o.measured(d, t)
            wins.append(got)
            log(f"w{w + 1} tick {o.tick()} " + json.dumps({k: round(v, 3) for k, v in got.items()}))
            for ln in m.lines:
                log("   " + ln)
        lane_read = o._send(LANES_LUA)
    return wins, lane_read, version

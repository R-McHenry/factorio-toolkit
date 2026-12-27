"""Join and Tap on bare ground in the planner's game, all cases at once: python3.12 keystone/bench/lanes_bench.py FOLDER
(under .game/). Only `fk sim start/run`, `fk paste` and `fk game` reads and writes: no handler is registered anywhere.
Sources are steel chests behind loaders, refilled at each read; drains are loaders into steel chests, emptied at each read,
so a maker's draw and a lane's delivery are counted by the chests. Sides: items standing on each side of the drain belts
at each read (a free-running belt's fill is in proportion to what it carries)."""
import os, subprocess, sys, json
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
FOLDER = os.path.join(".game", sys.argv[1])
COLS, DRAIN = 4, 6


def fk(*a, keep=False):
    r = subprocess.run([sys.executable, "-m", "fk", *a], capture_output=True, text=True, env={**os.environ, "FK_HINDSIGHT": "off", "FK_CHECKPOINT_HOURS": "1"})
    if r.returncode not in (0, 1) or (r.returncode and keep): sys.exit(f"fk {' '.join(a)[:200]}\n{r.stdout[-1500:]}{r.stderr[-1500:]}")
    return r.stdout


def lua(body, data=None):
    path = os.path.join(FOLDER, "cmd.lua")
    open(path, "w").write((f"local DATA = helpers.json_to_table([==[{json.dumps(data)}]==])\n" if data is not None else "") + body)
    return fk("game", "--file", path, "--sim", "--folder", FOLDER, keep=True)


# a source: kind 'full' (fast, 30), 'slow' (yellow, 15), 'side' (one side only: a fast belt side-loading the port's belt)
def src(n, x, y, d="w", kind="full", item="iron-plate"): return dict(n=n, x=x, y=y, d=d, kind=kind, item=item)
def out(n, x, y, d="s", sink=True): return dict(n=n, x=x, y=y, d=d, sink=sink)

CASES = []
def case(name, pieces, ins, outs, belts=()): CASES.append(dict(name=name, pieces=pieces, ins=ins, outs=outs, belts=list(belts)))
def join(name, k, m, kinds=None, side="w"):
    kinds = kinds or ["full"] * k
    case(name, [(f"Join{'E' if side == 'e' else ''}{k}to{m}", 0, 0)], [src(f"a{i}", 11 if side == "e" else 0, 3 * i + 1, side, kind=kinds[i]) for i in range(k)],
         [out(f"p{p}", 4 + p, 21) for p in range(m)])
join("join 2>1 full", 2, 1)
join("join 2>2 full", 2, 2)
join("join 4>4 full", 4, 4)
join("join 4>4, a0 at 15", 4, 4, ["slow", "full", "full", "full"])
join("join 2>2, a0 stop/back", 2, 2)
join("join 2>2, a0 one side", 2, 2, ["side", "full"])
join("join running", 2, 2)
join("east 2>1 full", 2, 1, side="e")
join("east 2>2 full", 2, 2, side="e")
join("east 4>4 full", 4, 4, side="e")
join("east 4>4, a0 at 15", 4, 4, ["slow", "full", "full", "full"], side="e")
join("east 2>2, a0 one side", 2, 2, ["side", "full"], side="e")

def taps(name, kind, stuck=False, south=(0, 1, 2, 3), end="W", lanes=4):
    x, out_x, d = (1, 0, "w") if end == "W" else (0, 4, "e")
    case(name, [(f"Tap{end}{lanes}", 0, 0), (f"Tap{end}{lanes}", 0, 16)], [src(f"in{p}", x + p, 0, "n", kind) for p in range(lanes)],
         [out("tap1", out_x, 4, d, not stuck), out("tap2", out_x, 20, d)] + [out(f"south{p}", x + p, 30, "s", p in south) for p in range(lanes)],
         [(x + p, 15) for p in range(lanes)])          # the lanes' row between the two taps
def beside(x):
    """A copper group of four full lanes at places x..x+3, past both taps."""
    c = CASES[-1]
    c["ins"] += [src(f"cu{p}", x + p, 0, "n", item="copper-plate") for p in range(4)]
    c["outs"] += [out(f"cu{p}", x + p, 30) for p in range(4)]
    c["belts"] += [(x + p, y) for p in range(4) for y in range(31)]
    return len(CASES) - 1
taps("tap x2 full", "full")
taps("tap x2, first user stuck", "full", stuck=True)
taps("tap 60 in, 90 asked (30+30+south0)", "slow", south=(0,))
taps("tap 30 in on two places, 60 asked", "slow")
for p in (0, 1): CASES[-1]["ins"][p]["kind"] = "none"
CASES[-1]["ins"] = CASES[-1]["ins"][2:]
taps("tap x2 beside copper group", "full")
NEIGHBOURS = [beside(7)]                 # its places begin past the two free cells east
taps("east tap x2 full", "full", end="E")
taps("east tap x2, first user stuck", "full", stuck=True, end="E")
taps("east tap x2 beside copper group", "full", end="E")
NEIGHBOURS.append(beside(-6))            # to the west: the taken belts here leave east
taps("east tap, one lane laid", "full", end="E", lanes=1, south=(0,))
taps("east tap, two lanes laid", "full", end="E", lanes=2, south=(0, 1))
taps("west tap, one lane laid", "full", lanes=1, south=(0,))
taps("west tap, two lanes laid", "full", lanes=2, south=(0, 1))


def origin(i): return 40 + 32 * (i % COLS), 40 + 56 * (i // COLS)

RIG = r'''
local s, F = game.surfaces.nauvis, game.forces.player
local D = {n = {0, -1, 0}, s = {0, 1, 8}, e = {1, 0, 4}, w = {-1, 0, 12}}
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name .. " " .. t.position[1] .. "," .. t.position[2]) return e end
storage.lanes = storage.lanes or {src = {}, drain = {}}
local S = storage.lanes
for _, c in ipairs(DATA) do
  for _, b in ipairs(c.belts or {}) do ent{name = "fast-transport-belt", position = {c.x + b[1] + .5, c.y + b[2] + .5}, direction = 8} end
  for _, p in ipairs(c.ins) do
    local dx, dy = D[p.d][1], D[p.d][2]
    local dir = (D[p.d][3] + 8) % 16
    local slow = p.kind == "slow"
    local belt, loader = slow and "transport-belt" or "fast-transport-belt", slow and "loader" or "fast-loader"
    local px, py = c.x + p.x + .5, c.y + p.y + .5
    local chest
    if p.kind == "side" then     -- ports facing west or east
      for k = 1, 8 do ent{name = belt, position = {px + dx * k, py}, direction = dir} end
      ent{name = belt, position = {px + dx * 7, py - 1}, direction = 8}
      ent{name = loader, position = {px + dx * 7, py - 2.5}, direction = 8, type = "output"}
      chest = ent{name = "steel-chest", position = {px + dx * 7, py - 4}}
    else
      for k = 1, 3 do ent{name = belt, position = {px + dx * k, py + dy * k}, direction = dir} end
      ent{name = loader, position = {px + dx * 4.5, py + dy * 4.5}, direction = dir, type = "output"}
      chest = ent{name = "steel-chest", position = {px + dx * 6, py + dy * 6}}
    end
    chest.insert{name = p.item, count = 4800}
    S.src[#S.src + 1] = {case = c.i, n = p.n, e = chest, item = p.item, on = true}
  end
  for _, p in ipairs(c.outs) do
    local dx, dy, dir = D[p.d][1], D[p.d][2], D[p.d][3]
    local px, py = c.x + p.x + .5, c.y + p.y + .5
    local belts = {}
    for k = 1, DRAIN do belts[k] = ent{name = "fast-transport-belt", position = {px + dx * k, py + dy * k}, direction = dir} end
    local chest
    if p.sink then
      ent{name = "fast-loader", position = {px + dx * (DRAIN + 1.5), py + dy * (DRAIN + 1.5)}, direction = dir, type = "input"}
      chest = ent{name = "steel-chest", position = {px + dx * (DRAIN + 3), py + dy * (DRAIN + 3)}}
    end
    S.drain[#S.drain + 1] = {case = c.i, n = p.n, e = chest, belts = belts}
  end
end
rcon.print("rig ok")
'''

READ = r'''
local S, o = storage.lanes, {}
o[#o + 1] = "tick|" .. game.tick
for _, q in ipairs(S.src) do
  local left = q.e.get_item_count(q.item)
  o[#o + 1] = table.concat({"in", q.case, q.n, q.on and 4800 - left or 0}, "|")
  q.e.get_inventory(defines.inventory.chest).clear()
  if q.on then q.e.insert{name = q.item, count = 4800} end
end
for _, q in ipairs(S.drain) do
  local got, other, side = 0, 0, {0, 0}
  if q.e then
    for _, c in pairs(q.e.get_inventory(defines.inventory.chest).get_contents()) do
      if (c.name == "copper-plate") == (q.n:sub(1, 2) == "cu") then got = got + c.count else other = other + c.count end
    end
    q.e.get_inventory(defines.inventory.chest).clear()
  end
  for _, b in ipairs(q.belts) do for i = 1, 2 do side[i] = side[i] + b.get_transport_line(i).get_item_count() end end
  o[#o + 1] = table.concat({"out", q.case, q.n, got, other, side[1], side[2]}, "|")
end
rcon.print(table.concat(o, "\n"))
'''


def read():
    rows = [l.split("|") for l in lua(READ).splitlines() if "|" in l]
    return int(rows[0][1]), {(r[0], int(r[1]), r[2]): [int(v) for v in r[3:]] for r in rows[1:]}


def phase(title):
    """60 s to settle, then 5 minutes in three reads of 100 s -> the table."""
    fk("sim", "run", "60s", "--folder", FOLDER, keep=True)
    t0, _ = read(); total = {}
    for _ in range(3):
        fk("sim", "run", "100s", "--folder", FOLDER, keep=True)
        t1, got = read()
        for k, v in got.items():
            total[k] = [a + b for a, b in zip(total.get(k, [0] * len(v)), v)]
    secs = (t1 - t0) / 60
    print(f"== {title}: {secs:.0f} s", flush=True)
    for i, c in enumerate(CASES):
        ins = " ".join(f"{n} {v[0] / secs:.1f}" for (kind, j, n), v in total.items() if kind == "in" and j == i)
        outs = []
        for (kind, j, n), v in total.items():
            if kind != "out" or j != i: continue
            sides = f" ({v[2] / 3:.0f}/{v[3] / 3:.0f})"
            outs.append(f"{n} {v[0] / secs:.1f}{sides}" + (f" WRONG ITEM {v[1]}" if v[1] else ""))
        print(f"{c['name']}: in {ins} | out {'  '.join(outs)}", flush=True)


def stamp(i, h=22):
    X, Y = origin(i)
    return set(lua(f'ARGS = {{words = {{"{X},{Y}", "9", "{h}"}}}}\n' + open("keystone/bench/stamp.lua").read()).split("\n")) - {""}


def paste(name, x, y):
    print("  paste", name, "->", fk("paste", os.path.join(".game", "mod", f"lanes-{name}.fkp") if name[0].isupper() else name,
                                     f"@{x},{y}", "--sim", "--folder", FOLDER, keep=True).strip().splitlines()[-1][:150])


def rig(cases):
    lua(f"local DRAIN = {DRAIN}\n" + RIG, cases)


def main():
    os.makedirs(FOLDER, exist_ok=True)
    blocks = sorted({p[0] for c in CASES for p in c["pieces"]} | {"Join3to2", "Join3to4"})
    r = subprocess.run([sys.executable, "keystone/bench/lanes_make.py", *blocks], capture_output=True, text=True)
    print("\n".join(l for l in r.stdout.splitlines() if "complete" in l or "ERR" in l))
    if not os.path.exists(os.path.join(FOLDER, "planner")): fk("sim", "start", "--kickoff", "--folder", FOLDER, keep=True)
    fk("sim", "stop", "--folder", FOLDER); fk("sim", "start", "--folder", FOLDER); fk("sim", "load", "start", "--folder", FOLDER, keep=True)
    lua('''local s = game.surfaces.nauvis s.request_to_generate_chunks({100, 200}, 9) s.force_generate_chunk_requests()
for _, e in pairs(s.find_entities_filtered{area = {{0, 0}, {200, 400}}, type = {"tree", "simple-entity", "resource", "cliff", "fish"}}) do e.destroy() end
local t = {} for i = 0, 199 do for j = 0, 399 do t[#t + 1] = {name = "grass-1", position = {i, j}} end end s.set_tiles(t) rcon.print("ground")''')
    for i, c in enumerate(CASES):
        X, Y = origin(i)
        for name, dx, dy in c["pieces"]: paste(name, X + dx, Y + dy)
    rig([dict(i=i, x=origin(i)[0], y=origin(i)[1], ins=c["ins"], outs=c["outs"], belts=c["belts"]) for i, c in enumerate(CASES)])
    run = next(i for i, c in enumerate(CASES) if c["name"] == "join running")
    stop = next(i for i, c in enumerate(CASES) if "stop/back" in c["name"])
    X, Y = origin(run)
    phase("all as laid")

    # a0 of the stop case off; a third maker pasted into the running 2>2
    lua(f'for _, q in ipairs(storage.lanes.src) do if q.case == {stop} and q.n == "a0" then q.on = false q.e.get_inventory(defines.inventory.chest).clear() end end rcon.print("off")')
    before = stamp(run)
    paste("Join3to2", X, Y)
    after = stamp(run)
    print(f"maker added: of {len(before)} standing, gone or changed {len(before - after)}, new {len(after - before)}")
    rig([dict(i=run, x=X, y=Y, ins=[src("a2", 0, 7)], outs=[])])
    phase("a0 stopped; running join has its third maker")

    lua(f'for _, q in ipairs(storage.lanes.src) do if q.case == {stop} and q.n == "a0" then q.on = true q.e.insert{{name = q.item, count = 4800}} end end rcon.print("on")')
    before = stamp(run, 30)
    paste("Join3to4", X, Y)
    rig([dict(i=run, x=X, y=Y, ins=[], outs=[out(f"p{p}", 4 + p, 21) for p in (2, 3)])])
    after = stamp(run, 30)
    print(f"two lanes added: of {len(before)} standing, gone or changed {len(before - after)}, new {len(after - before)}")
    phase("a0 back; running join has lanes 3 and 4")

    for n in NEIGHBOURS:
        print(lua('''local s = game.surfaces.nauvis local mixed, fe, cu = 0, 0, 0
local x, y = ''' + "%d, %d" % origin(n) + '''
for _, e in pairs(s.find_entities_filtered{area = {{x - 8, y - 4}, {x + 12, y + 38}}, type = {"transport-belt", "underground-belt", "splitter"}}) do
  for i = 1, e.get_max_transport_line_index() do local n = 0
    for _, c in pairs(e.get_transport_line(i).get_contents()) do n = n + 1 if c.name == "iron-plate" then fe = fe + c.count else cu = cu + c.count end end
    if n > 1 then mixed = mixed + 1 end end end
rcon.print("''' + CASES[n]["name"] + ''': lines with two items " .. mixed .. ", iron on belts " .. fe .. ", copper on belts " .. cu)'''))
    print(fk("sim", "stop", "--folder", FOLDER).strip()[-80:])


if __name__ == "__main__":
    main()

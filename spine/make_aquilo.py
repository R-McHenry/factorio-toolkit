"""Aquilo: the works, with heat pipes led to everything that would freeze and concrete under what stands on ice."""
from base import *
from trail import *
from make_lantern import ent
from make_landfall import MAKER, ROCKET, ask, robots
from make_gleba import pick, under
import heapq
import fk

COLD = json.load(open(os.path.join(HERE, "cold.json")))     # entity -> [kW it takes to keep warm, whether ice melts under it]
belt = [(x, -11, "E") for x in range(-29, -9)] + [(-9, y, "S") for y in range(-11, 0)] + [(x, 0, "E") for x in range(-9, 18)] \
    + [(18, y, "S") for y in range(0, 3)]
# The power's heat and the hearth's are two nets. POWER: the pipes between the two towers and their exchangers; APART: the cells beside those pipes and before
# the towers' other sides, where a pipe of the hearth's would join them. ROOTS: the hearth's sides that its pipes start from
POWER = [(-22, -21), (-21, -21), (-20, -21), (-18, -23), (-18, -19)]
APART = frozenset({(x + a, y + b) for x, y in POWER for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))} | {(-20, -25), (-20, -17), (-22, -23), (-22, -19)})
ROOTS = [(-15, 7), (-13, 9)]
works = [f"transport-belt {x},{y} {d}" for x, y, d in belt]
works += [  # ice onto the belt and off it, fuel into stock, and what stock has over to the towers
    "fast-inserter -29,-12 N", "fast-inserter -24,-12 S", "fast-inserter -22,-22 W" + under("solid-fuel", 60, ">"), "fast-inserter -22,-20 W" + under("solid-fuel", 60, ">"),      # the hearth first: a tower burns all it gets, however hot
    "inserter -26,-21 E" + under("solid-fuel", 200), "passive-provider-chest -27,-21",
    "requester-chest -23,-24 " + ask({"rocket-fuel": 20}), "requester-chest -23,-18 " + ask({"rocket-fuel": 20}),
    *[f"heat-pipe {x},{y} N" for x, y in POWER], *[f"requester-chest {x},{y} " + ask({"solid-fuel": 60, "rocket-fuel": 20}) for x, y in ((-18, 10), (-16, 12))],
    # ice platform for the lines over the sea, from the first ice on
    "inserter -30,-26 W", "requester-chest -31,-26 " + ask({"ice": 200}), "inserter -26,-26 W" + under("ice-platform", 160), "passive-provider-chest -25,-26",
    # lithium by way of two furnaces onto the north lane, and into the fluoroketone
    "inserter -9,5 S", "inserter -2,5 S", "inserter -9,1 S", "inserter -2,1 S",
    "inserter -11,7 W", "requester-chest -12,7 " + ask({"holmium-plate": 50}), "inserter -4,7 W", "requester-chest -5,7 " + ask({"holmium-plate": 50}),
    "long-handed-inserter 1,8 W", "inserter 4,10 S", "requester-chest 4,11 " + ask({"solid-fuel": 20}),
    # packs in from the belt, out to stock
    "inserter -6,-1 S", "inserter 2,-1 S", "inserter 10,-1 S", "inserter 11,1 N",
    "inserter -5,-7 S", "inserter 3,-7 S", "inserter 11,-7 S", "inserter 12,7 N",
    "passive-provider-chest -5,-8", "passive-provider-chest 3,-8", "passive-provider-chest 11,-8", "passive-provider-chest 12,8",
    # ice nobody took: the belt's far end grinds it, and till that stands and is warm a chest at the near end holds 2400, or the ice stops the
    # ammonia, that the fuel, and that the heat
    "fast-inserter -23,-10 N" + pick("ice"), "passive-provider-chest -23,-9",
    "fast-inserter 17,2 E" + pick("ice"), "fast-inserter 17,4 E" + pick("ice"),
    *[f"transport-belt {x},{y} {d}" for x, y, d in ((16, 5, "E"), (17, 5, "E"), (18, 5, "N"), (18, 4, "N"))],
    # lithium plates into stock, and the cryogenic plants made of them
    "inserter 4,1 N" + under("lithium-plate", 300), "passive-provider-chest 4,2",
    "assembling-machine-2 -14,2 recipe=cryogenic-plant", "inserter -14,4 S", "inserter -16,2 E" + under("cryogenic-plant", 4), "passive-provider-chest -17,2",
    "requester-chest -14,5 " + ask({"processing-unit": 40, "superconductor": 40, "lithium-plate": 40, "refined-concrete": 80}),
    # quantum processors and railguns
    "inserter -8,-16 W", "requester-chest -9,-16 " + ask({"processing-unit": 20, "tungsten-carbide": 20, "superconductor": 20, "carbon-fiber": 20, "lithium-plate": 40}),
    "inserter -3,-14 W", "passive-provider-chest -2,-14",
    "inserter -4,-20 W", "requester-chest -5,-20 " + ask({"tungsten-plate": 60, "superconductor": 100, "carbon-fiber": 40, "quantum-processor": 100}),
    "inserter -1,-17 N", "passive-provider-chest -1,-16",
    # the yard: pad and first port stand with the west corner, warm from the start; then the other ports, the maker of the silo and the silo
    "pad: cargo-landing-pad -28,10", "port: roboport -20,-7", *[f"port_s{y}: storage-chest -23,{y}" for y in range(-8, -5)], *[f"robots{i}: {r}" for i, r in enumerate(robots(-17, -7, -18, "E"))], "roboport -3,-27", "roboport 10,15", "storage-chest 13,10", "storage-chest 13,11", "storage-chest 13,12", "storage-chest 13,13",
    "silo: rocket-silo 13,-23 recipe=rocket-part use_transitional_requests=true",
    "silo_hand1: fast-inserter 8,-23 W", "silo_load: requester-chest 7,-23 " + ask(ROCKET),
    "silo_maker: assembling-machine-2 20,-24 recipe=rocket-silo", "silo_hand2: fast-inserter 19,-22 S", "silo_hand3: fast-inserter 20,-26 S", "silo_out: passive-provider-chest 20,-27",
    "silo_parts: requester-chest 19,-21 " + ask(MAKER)]
works += [f"solar-panel {x},{y}" for x, y in     # a few kilowatts, enough to melt the first ice
          [(x, y) for y in (-7, -4) for x in (-29, -26)] + [(x, -4) for x in (-23, -17, -14)] + [(x, 4) for x in range(-29, -19, 3)]]


BOXES = json.load(open(os.path.join(os.path.dirname(fk.__file__), "facts", "data", "fluidboxes.json")))["entities"]
STEP = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}


def mouths(lay):
    """The cells just outside each machine's fluid connections."""
    out = set()
    for e in lay.entities.values():
        if e.name in BOXES and e.name not in ("pipe", "pipe-to-ground"):
            d, (x, y) = (lay.dir(e) or 0), lay.xy(e)
            w, h = BOXES[e.name]["size"]
            if d in (4, 12):
                w, h = h, w
            for b in BOXES[e.name]["boxes"]:
                for c in b["connections"]:
                    if c.get("type", "normal") == "normal":
                        ax, ay = c["at"][d // 4]
                        dx, dy = STEP[(c["dir"] + d) % 16]
                        out.add((math.floor(x + ax + (0 if w % 2 == 0 else 0.5)) + dx, math.floor(y + ay + (0 if h % 2 == 0 else 0.5)) + dy))
    return out


def straights(lay):
    """Runs of plain pipe that could dive: each cell's own pipe goes straight on through it and meets nothing at its sides."""
    pipe = {tuple(lay.xy(e)): k for k, e in lay.entities.items() if e.name == "pipe"}
    open_ = {}
    for e in lay.entities.values():
        if e.name == "pipe-to-ground":
            x, y = lay.xy(e)
            dx, dy = STEP[lay.dir(e) or 0]
            open_[x, y] = (x + dx, y + dy)
    port = mouths(lay)
    def met(c, n):
        return n in pipe or open_.get(n) == c
    runs = []
    for ax in ((1, 0), (0, 1)):
        side = (ax[1], ax[0])
        good = {c for c in pipe if c not in port and met(c, (c[0] + ax[0], c[1] + ax[1])) and met(c, (c[0] - ax[0], c[1] - ax[1]))
                and not met(c, (c[0] + side[0], c[1] + side[1])) and not met(c, (c[0] - side[0], c[1] - side[1]))}
        for c in sorted(good):
            if (c[0] - ax[0], c[1] - ax[1]) not in good:
                run = [c]
                while (run[-1][0] + ax[0], run[-1][1] + ax[1]) in good:
                    run.append((run[-1][0] + ax[0], run[-1][1] + ax[1]))
                if len(run) >= 3:
                    runs.append((ax, run))
    return pipe, runs


def level(lay):
    """Runs of belt that could dive: straight on both sides, and no hand and no other belt meets them."""
    belt = {tuple(lay.xy(e)): (k, lay.dir(e) or 0) for k, e in lay.entities.items() if e.name == "transport-belt"}
    met = set()
    for e in lay.entities.values():
        x, y = lay.xy(e)
        if "inserter" in e.name:
            n = 2 if "long" in e.name else 1
            dx, dy = STEP[lay.dir(e) or 0]
            met |= {(x + n * dx, y + n * dy), (x - n * dx, y - n * dy)}
        if e.name == "recycler":
            met |= {(x - 1, y - 3), (x, y - 3)}
    good = {}
    for c, (k, d) in belt.items():
        dx, dy = STEP[d]
        back, on = (c[0] - dx, c[1] - dy), (c[0] + dx, c[1] + dy)
        side = [(c[0] + dy, c[1] + dx), (c[0] - dy, c[1] - dx)]
        if belt.get(back, (0, 0, -1))[1] == d == belt.get(on, (0, -1))[1] and c not in met \
                and not any(n in belt and (n[0] + STEP[belt[n][1]][0], n[1] + STEP[belt[n][1]][1]) == c for n in side):
            good[c] = d
    runs = []
    for c, d in sorted(good.items()):
        dx, dy = STEP[d]
        if good.get((c[0] - dx, c[1] - dy)) != d:
            run = [c]
            while good.get((run[-1][0] + dx, run[-1][1] + dy)) == d:
                run.append((run[-1][0] + dx, run[-1][1] + dy))
            if len(run) >= 3:
                runs.append(((dx, dy), run))
    return {c: k for c, (k, _) in belt.items()}, runs


# kept free of pipes for the heat to come in by: between the pack makers, by the coolers, between the lithium and the ketone
LANES = rect(-1, -10, -1, -1) | rect(7, -10, 7, -1) | rect(14, -16, 14, -9) | rect(6, -16, 6, -10) | rect(-8, -9, 14, -9) | rect(0, 1, 0, 12) | {(-1, 1)} | rect(-6, 1, -6, 11) \
    | rect(7, -18, 17, -18) | rect(0, -17, 3, -17) | rect(20, -8, 20, -1) | rect(17, 6, 19, 6) | rect(19, 1, 19, 3) | rect(8, 2, 8, 9) | rect(-3, -13, -3, -10) | rect(17, -8, 17, -1) | rect(19, 4, 19, 6) | rect(17, 3, 18, 3) | rect(-3, -8, -3, -7)
works += [f"heat-pipe {x},{y} N" for x, y in sorted(LANES)]


def warm(lay, box, bad, roots, lanes=(), dear=frozenset()):
    """Heat pipes from `roots` (cells beside a tower's or a pipe's end) until each entity that freezes has one within
    a tile of it: the nearest cold thing is joined next, by the shortest way over free cells, and where that way
    crosses a straight run of pipe or belt the run dives under it. `lanes`: cells the route was kept off for this, cheap to take;
    `dear`: cells that cost a platform. Returns the layout, the cells laid and what stays cold."""
    x0, y0, x1, y1 = box
    pipe, runs = straights(lay)
    lines, more = level(lay)
    under = {}                                      # a cell of a run -> the run and its place in it
    for ax, run in runs + more:
        for i, c in enumerate(run):
            under[c] = (ax, run, i)
    taken = (set(bad) | cells(lay)) - set(under)
    ends = set()
    hot = {tuple(lay.xy(e)) for e in lay.entities.values() if e.name == "heat-pipe"}

    def cold():
        todo = {}
        for k, e in lay.entities.items():
            if COLD.get(e.name, [0])[0]:
                cs = {tuple(c) for c in lay.cells(CAT, e)}
                ring = {(x + a, y + b) for x, y in cs for a in (-1, 0, 1) for b in (-1, 0, 1)} - cs
                if not ring & hot and not ring & tree:
                    todo[k] = ring
        return todo
    tree, laid = set(roots), [r for r in roots if r not in hot]
    todo = cold()
    while todo:
        want = {}
        for k, r in todo.items():
            for c in r:
                want.setdefault(c, set()).add(k)
        dist, back, heap, hit = {c: 0 for c in tree}, {}, [(0, c) for c in tree], None
        heapq.heapify(heap)
        while heap:
            g, c = heapq.heappop(heap)
            if g > dist[c]:
                continue
            if c in want and c not in tree:
                hit = c
                break
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (c[0] + dx, c[1] + dy)
                if n in taken or n in ends or not (x0 <= n[0] <= x1 and y0 <= n[1] <= y1):
                    continue
                h = g + (0.3 if n in lanes else 4 if n in dear else 1) - 0.05 * min(len(want.get(n, ())), 4)
                if n in under:
                    ax, run, i = under[n]
                    if (dx, dy) in (ax, (-ax[0], -ax[1])) or i in (0, len(run) - 1):      # straight over it, not at its ends
                        continue
                    h += 4
                if c in under and (c[0] - back[c][0], c[1] - back[c][1]) != (dx, dy):
                    continue
                if h < dist.get(n, 1e9):
                    dist[n], back[n] = h, c
                    heapq.heappush(heap, (h, n))
        if hit is None:
            break
        while hit not in tree:
            if hit in under:                        # the run dives here: up to nine cells between its two mouths
                ax, run, i = under[hit]
                of, name, reach = (pipe, "pipe-to-ground", 5) if hit in pipe else (lines, "underground-belt", 2)
                a, b = max(0, i - reach), min(len(run) - 1, i + reach)
                rot = {(1, 0): 4, (0, 1): 8, (-1, 0): 12, (0, -1): 0}[ax]
                first, last = lay.entities[of[run[a]]], lay.entities[of[run[b]]]
                lay = lay.with_entities(remove=[of[c] for c in run[a:b + 1]])
                if name == "pipe-to-ground":
                    new = [lay.entity(first.key, name, *run[a], (rot + 8) % 16), lay.entity(last.key, name, *run[b], rot)]
                else:
                    new = [lay.entity(first.key, name, *run[a], rot, {"type": "input"}), lay.entity(last.key, name, *run[b], rot, {"type": "output"})]
                lay = lay.with_entities(add=[dataclasses.replace(n, attrs=tuple(o.attrs) + tuple(n.attrs)) for n, o in zip(new, (first, last))])
                for c in run:
                    under.pop(c, None)
                taken |= set(run[:a + 1]) | set(run[b:])
                for rest in (run[:a], run[b + 1:]):         # what is left of the run on either side can dive again
                    if len(rest) >= 3:
                        taken -= set(rest)
                        under.update({c: (ax, rest, j) for j, c in enumerate(rest)})
                ends |= {run[a], run[b]}
            tree.add(hit)
            laid.append(hit)
            hit = back[hit]
        todo = cold()
    return lay, laid, sorted((lay.entities[k].name, tuple(lay.xy(lay.entities[k]))) for k in todo)


def heated(owner, box, bad, roots, lanes=()):
    def edit(d, lay):
        lay = lay.with_entities(remove=[k for k, e in lay.entities.items() if e.name == "heat-pipe" and tuple(lay.xy(e)) in lanes])
        lay, laid, lost = warm(lay, box, bad, roots, lanes)
        lay = lay.with_entities(add=[lay.entity(f"{owner}/warm{x}_{y}", "heat-pipe", x, y, 0) for x, y in laid])
        kw = sum(COLD.get(e.name, [0])[0] for e in lay.entities.values())
        print(f"  {len(laid)} heat pipes, {kw / 1000:.1f} MW to keep warm" + (f"; COLD: {lost[:12]} ({len(lost)})" if lost else ""))
        return d, lay
    return edit


def floor(name, lay, ice, sea):
    """out/NAME_floor.lua: ice platform under what stands on the sea, concrete under what melts ice, as tile ghosts."""
    con, plat = set(), set()
    for e in lay.entities.values():
        cs = {tuple(c) for c in lay.cells(CAT, e)}
        if e.name != "offshore-pump":
            plat |= cs & sea
        if COLD.get(e.name, [0, 0])[1]:
            con |= cs & (ice | sea)
    tiles = [f'{{"{t}", {x}, {y}}}' for t, cs in (("ice-platform", plat), ("concrete", con)) for x, y in sorted(cs, key=lambda c: (c[1], c[0]))]
    with open(os.path.join(OUT, name + "_floor.lua"), "w", encoding="utf8", newline="\n") as f:
        f.write(f"""-- The floor of {name}, laid as tile ghosts before its paste: ice platform on the sea, concrete under what melts ice.
-- Written by its make script. Run again when the platforms stand: concrete goes on top of them. A cell that has its ghost is
-- left alone: robots build neither of two alike.
local s, n = game.surfaces.aquilo, 0
local function waits(name, x, y)
  for _, g in ipairs(s.find_entities_filtered{{type = "tile-ghost", area = {{{{x + 0.1, y + 0.1}}, {{x + 0.9, y + 0.9}}}}}}) do
    if g.ghost_name == name then return true end
  end
end
for _, t in ipairs{{{", ".join(tiles)}}} do
  local at = s.get_tile(t[2], t[3])
  if at.name ~= t[1] and at.name ~= "frozen-" .. t[1] and not (t[1] == "ice-platform" and not at.collides_with("water_tile")) and not (t[1] == "concrete" and at.collides_with("water_tile"))
     and not waits(t[1], t[2], t[3]) then
    if s.create_entity{{name = "tile-ghost", inner_name = t[1], position = {{t[2] + 0.5, t[3] + 0.5}}, force = "player"}} then n = n + 1 end
  end
end
rcon.print(n .. " floor ghosts")
""")
    return con, plat


def line(lay, base, net, start, wells, box, sea):
    """`lay` with a pumpjack on the nearest of `wells`, its pipe overland to `start` (the cell outside the works' port) and
    medium poles beside it from the nearest one of `base`. The sea is crossed on ice platform, as little as may be."""
    name, shut = net, cells(lay)
    jacks = {}
    for x, y in wells:
        for rot in (0, 4, 8, 12):
            j = lay.entity(f"hands/{name}_jack", "pumpjack", x, y, rot)
            one = lay.with_entities(remove=list(lay.entities), add=[j])
            jacks[next(iter(mouths(one)))] = j
    dist, back, heap = {start: 0}, {}, [(0, start)]
    grounds = {c for x, y in wells for c in rect(x - 1, y - 1, x + 1, y + 1)}
    while heap:
        g, c = heapq.heappop(heap)
        if g > dist[c]:
            continue
        if c in jacks:
            break
        for dx, dy in STEP.values():
            n = (c[0] + dx, c[1] + dy)
            tight = sum((n[0] + a, n[1] + b) in shut for a in (-1, 0, 1) for b in (-1, 0, 1))
            h = g + (4 if n in sea else 1) + 2 * tight
            if n not in shut and n not in grounds and box[0] <= n[0] <= box[2] and box[1] <= n[1] <= box[3] and h < dist.get(n, 1e9):
                dist[n], back[n] = h, c
                heapq.heappush(heap, (h, n))
    way = [c]
    while way[-1] != start:
        way.append(back[way[-1]])
    pipe = [dataclasses.replace(lay.entity(f"~{net}/line{i}", "pipe", x, y, 0), attrs=(("net", net),)) for i, (x, y) in enumerate(way)]
    lay = lay.with_entities(add=[jacks[c], *pipe])
    # poles from the works' nearest to the jack, two cells off the pipe so the heat has its lane
    route, taken = way[::-1], cells(lay) | {(x + a, y + b) for x, y in way for a in (-1, 0, 1) for b in (-1, 0, 1)}
    first = min((k for k, e in base.entities.items() if is_pole(e)), key=lambda k: math.dist(base.xy(base.entities[k]), start))
    at = base.xy(base.entities[first])
    posts, i = [], 0
    while i < len(route) - 1:
        best = None
        for j in range(i, len(route)):
            for a in range(-3, 4):
                for b in range(-3, 4):
                    p = (route[j][0] + a, route[j][1] + b)
                    if p not in taken and math.dist(p, at) <= 9:
                        best = max(best or (-1,), (j - 2 * (p in sea), -abs(a) - abs(b), p))
        if best is None or best[0] < i and posts:
            raise SystemExit(f"{name}: no room for a pole after {at}")
        i, at = max(best[0], i + 1), best[2]
        posts.append(at)
        taken.add(at)
    # a port as far out as the works' own still link to, by one of the poles: its robots lay the rest
    ports = [base.xy(e) for e in base.entities.values() if e.name == "roboport"]
    spots = [(math.dist((x, y), way[0]) + 3 * len(body & sea), x, y) for px, py in posts for x in range(px - 5, px + 6) for y in range(py - 5, py + 6)
             for body in [rect(x - 2, y - 2, x + 1, y + 1)] if not body & taken and body & rect(px - 3, py - 3, px + 3, py + 3)
             and any(max(abs(x - a), abs(y - b)) <= 48 for a, b in ports)]
    _, x, y = min(spots)
    print(f"  {name}: well {way[0]}, port {(x, y)}")
    lay = lay.with_entities(add=[lay.entity(f"hands/{name}_port", "roboport", x, y, 0)])
    lay = lay.with_entities(add=[lay.entity(f"hands/{name}_pole{i}", "medium-electric-pole", x, y, 0) for i, (x, y) in enumerate(posts)])
    ks = [first] + [f"hands/{name}_pole{i}" for i in range(len(posts))]
    lay = dataclasses.replace(lay, wires=tuple(lay.wires) + tuple(WireRec("0", "copper", *sorted(p)) for p in zip(ks, ks[1:])))
    return lay


def lines(lay, wanted, box, sea):
    """out/aquilo_lines.fkp: the lines of the wells across the sea, heat pipes led along them from the works' own."""
    base = lay
    for net, start, wells in wanted:
        lay = line(lay, base, net, start, wells, box, sea)
    hot = [tuple(lay.xy(e)) for e in base.entities.values() if e.name == "heat-pipe" and tuple(lay.xy(e)) not in POWER]
    lay, laid, lost = warm(lay, box, APART, hot, dear=sea)
    lay = lay.with_entities(add=[lay.entity(f"hands/line_warm{x}_{y}", "heat-pipe", x, y, 0) for x, y in laid])
    tied = {k for w in lay.wires if w.colour == "copper" for k in (w.a, w.b) if {w.a, w.b} - set(base.entities)}    # the works' poles they hang on
    new = lay.with_entities(remove=[k for k in base.entities if k not in tied])
    new = dataclasses.replace(new, wires=tuple(w for w in new.wires if w.a in new.entities and w.b in new.entities))
    w = write_layout(new, os.path.join(OUT, "aquilo_lines.fkp"))
    con, plat = floor("aquilo_lines", new, SITES["aquilo", "ice"], sea)
    print(f"  lines: {w.entities} entities, {bill(new)}; {len(con)} concrete, {len(plat)} ice platform" + (f"; COLD {lost[:6]} ({len(lost)})" if lost else ""))


if __name__ == "__main__":
    ent("aquilo", works)
    force(research=HANDS)
    BOX = (-35, -33, 25, 17)
    sea = hard("aquilo")
    SITES["aquilo"] = sea - {(18, 0), (1, -22), (20, -21), (20, -20)}    # cells of sea filled for a corner of a machine
    d, lay = district("aquilo", box=BOX, planet="aquilo", before=[], edit=heated("hands", BOX, hard("aquilo") | rect(-35, 15, 12, 17) | APART, ROOTS, LANES), but=("sushi-end",))     # plates stand on their lane till a maker takes one: the end is the recycler, for ice
    # the west corner by itself: what makes the heat and the power, warm before the rest is built
    keep = {k for k, e in lay.entities.items() if e.name == "solar-panel" or is_pole(e) and lay.xy(e)[0] <= 0 or k.startswith(("hands/pad", "hands/port", "hands/robots")) or lay.xy(e)[0] <= -11 and lay.xy(e)[1] <= -6}
    keep |= {k for k, e in lay.entities.items() if tuple(lay.xy(e)) in rect(-18, 8, -14, 12)}        # the hearth, its hand and its chest
    pipes = {tuple(lay.xy(e)): k for k, e in lay.entities.items() if e.name == "heat-pipe" and tuple(lay.xy(e)) not in POWER}
    back, todo = {c: None for c in ROOTS}, list(ROOTS)            # every pipe's way back to the hearth
    for c in todo:
        for dx, dy in STEP.values():
            n = (c[0] + dx, c[1] + dy)
            if n in pipes and n not in back:
                back[n] = c
                todo.append(n)
    for c in [c for c, k in pipes.items() if k in keep and c in back]:
        while c is not None:
            keep.add(pipes[c])
            c = back[c]
    west = lay.with_entities(remove=[k for k in lay.entities if k not in keep])
    west = dataclasses.replace(west, wires=tuple(w for w in west.wires if w.a in keep and w.b in keep))
    pipes = {tuple(west.xy(e)) for e in west.entities.values() if e.name == "heat-pipe"}
    warmed = {c for c in back if c in pipes} | set(POWER)
    print("  farthest from the hearth:", max(sum(1 for _ in iter(lambda p=[c]: p.__setitem__(0, back[p[0]]) or p[0], None)) for c in back), "pipes; the two heats touch at", sorted(set(back) & (APART | set(POWER))))
    chill = [(e.name, west.xy(e)) for e in west.entities.values() if COLD.get(e.name, [0])[0]
             and not {(x + a, y + b) for x, y in west.cells(CAT, e) for a in (-1, 0, 1) for b in (-1, 0, 1)} & warmed]
    print("  west:", len(pipes - warmed), "heat pipes cut off,", "cold until the rest stands:", chill[:9], write_layout(west, os.path.join(OUT, "aquilo_west.fkp")).entities, "entities", islands(west)[:4])
    con, plat = floor("aquilo", lay, SITES["aquilo", "ice"], sea)
    print(len(con), "concrete", len(plat), "ice platform")
    con, plat = floor("aquilo_west", west, SITES["aquilo", "ice"], sea)
    print("  under the west corner:", len(con), "concrete", len(plat), "ice platform")
    write_layout(split(west, ["hands/pad"], os.path.join(OUT, "aquilo_pad.fkp")), os.path.join(OUT, "aquilo_west.fkp"))       # the pad lies south, the corner's end north: two stands for the spider
    lines(lay, [("brine", (1, 15), [(79, 2), (90, 10), (92, 17)]), ("fluor", (-3, 15), [(-50, 63)])], (-60, -20, 98, 80), hard("aquilo"))
    # what the works make for themselves, and the silo, are pasted when the rest stands
    rest = lay.with_entities(remove=["hands/pad"])            # the pad is out/aquilo_pad.fkp's alone: pasted over again it forgets what it asks for, and a ship lay over it with four hundred heat pipes for nobody
    for file, keys in (("aquilo_silo", ["hands/silo"]), ("aquilo_cells", [f"{k}/" for k in ("ket", "pk1", "pk2", "pk3", "pk4", "cool1", "cool2", "gun")])):
        rest = split(rest, keys, os.path.join(OUT, file + ".fkp"))
    print("  aquilo without them:", write_layout(rest, os.path.join(OUT, "aquilo.fkp")).entities, "entities")

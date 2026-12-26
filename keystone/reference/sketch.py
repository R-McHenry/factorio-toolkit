"""The whole run in one table, from the kit to the edge, and a check that nothing in it hangs in the air. python3.12 keystone/sketch.py   -> writes SKETCH.md
Rates are items a second at full work. m = measured, e = estimate. A stage: name, hours it takes (e), what it gives and draws as rates, what it gives and needs as things
(technologies, machines, places), launches it uses, packs' worth of research done in it (in units of 60 s: a 30 s unit is half). Change a line and run it again."""
import os
from collections import defaultdict
S = []
def stage(id, name, after, hours, gives="", draws="", has="", needs="", launches=0, research=0, mark="e", where="", module=""):
    r = lambda t: {k: float(v) for k, v in (x.split("=") for x in t.split())}
    S.append(dict(id=id, name=name, after=after.split(), hours=hours, gives=r(gives), draws=r(draws), has=has.split(), needs=needs.split(), launches=launches, research=research, mark=mark, where=where, module=module))
stage("F1", "Opening from the kit", "", .27, "iron=1.5 copper=.5 power=20", "power=.5", "robots reach-home drills", mark="m", where="round 8,8", module="opening")
stage("F2", "Near fields smelt in place", "F1", .31, "iron=3.1 copper=1.6 coal=1.5", "iron=1.5 copper=.5 coal=.4 power=1.6", "bus", "drills", mark="m", where="the near fields", module="Shelf, Tap, FromStock")
stage("F3", "Mall", "F2", .5, "", "power=.5", "mall-basic", "bus", mark="m", where="bus, slot 1 west", module="FirstMall")
stage("F4", "Second shelves; red and green; labs", "F3", .4, "iron=3.1 copper=1.9 red=.5 green=.5 lab=.2", "iron=3.75 copper=1.25 coal=.4 power=2.5", "labs steel-known", "mall-basic", research=100, mark="m", where="bus, slot 2 west", module="RedGreen, LabRow")
stage("F5", "Steel, brick, stone", "F4", .45, "steel=.5 brick=.5 stone=.5", "power=.5", "poles mall-steel", "steel-known", research=200, mark="m", where="118,141 and the near quarry", module="SmeltRow")
stage("F6", "Oil, red circuits, blue science", "F5", 1.2, "blue=.5 coal=1", "iron=.8 copper=1.7 steel=.5 crude=22 power=2 coal=.7", "oil plastic redcircuits roboports acid", "poles mall-steel", research=885, mark="m", where="wells at 11,-10; x 46..151, y 62..89", module="OilWorks, RedCircuits, BluePacks, PortWorks")
stage("M0", "The reactor's other half", "F6", .2, "power=20", "", "", "poles", where="beside the kit's plant: 2 of its exchangers and 4 of its turbines are left in the store", module="drawn (m0.fk), not played")
stage("M1", "Far iron; ports; a real smelter; robots", "F6 M0", 1, "iron=27 steel=1", "iron=5 power=3 coal=.7", "reach-east robots-many", "roboports", research=100, mark="m", where="275,-67; smelters at the bus head")
stage("L1", "Science at full work: 18 more labs, M1's iron onto the old bus, a third copper shelf", "M1", .15, "lab=.3 copper=1.5", "power=1", "labs-30", "labs reach-east", mark="m", where="labs beside the twelve, at 84..114,150; M1\'s iron onto the old bus", module="LabRow, Shelf. Played from ghosts in 6 minutes: red, green and blue 30 a minute; the blue only while red circuits lasted, until R1\'s refinery")
stage("R1", "A robot works, and home's oil through its one advanced refinery", "L1", .6, "", "iron=2 copper=1.3 steel=.25 power=1.5", "robots-100", "robots-many oil", mark="m", where="110,-52; iron off L1's line, copper off the near trunk", module="SwarmWorks. Played from ghosts: 98 robots 33 minutes after L1's save")
# LAND FIRST (26 December, by hand; notes/lessons.md). One PortLine wants 90 plastic a minute and F6's OilWorks gives 120 (both benched), so sixty ports an hour from the only red circuits there are: blue science stands while they are made, on the packs in store, till the seven wells feed a second line. A port is 45 steel, 45 gears, 45 red circuits and two big poles: 455 iron and 225 copper; of crude it takes what blue took.
stage("P1", "Ports before science: a bench for them on all red circuits; blue stands", "M1", .4, "port=.0167 copper=4.5", "iron=7.6 copper=3.75 blue=.5 power=2", "ports-made", "redcircuits reach-east", where="at F6's red circuits", module="modules/portline.fk: 60 an hour benched; three more copper shelves at the near field. First an arm east to the seven wells and the far copper, then to the great field at 922,-247, then the ground between")
stage("M2", "Mines: explosives, land-mine, their works; a hundred military packs", "P1", .5, "mine=.28", "iron=.4 coal=.1 power=.5", "mines land-cleared", "ports-made acid", research=270, where="beside the oil", module="make_mines.py works() makes 3,600 an hour. 270 red and green packs, 100 military, no blue. The ring of guns is out")
stage("M3", "Far copper and its smelters; stone", "M2 R1", .9, "copper=30 coal=15 stone=8", "power=4", "lubricant all-oil", "reach-east land-cleared robots-100", research=900, where="521,-164; smelters 165..188,-19..14. Stone at 377,315 not drawn", module="Mine, SmeltRow. Played from ghosts: 2 h 2 min with 40 robots, 40 min with 174 and the mall stocked ahead; 31 copper a second", mark="m")
# L2 (60 labs, red, green and blue doubled) stood here until the plays showed the labs far ahead: the silo known at 6:47, and no later stage short of research without it.
stage("O1", "The seven wells, first of all the ground the ports reach", "M2", .4, "", "power=1", "wells", "ports-made mines", where="375,-165", module="Spine's pumpjacks; its refinery is M4's, brought forward")
stage("P2", "A second line of ports twice the first, on the seven wells, and blue science again", "O1 M2", .5, "port=.0222 blue=.5", "iron=10 copper=5 crude=22 power=4", "", "wells ports-made", where="beside the wells' refinery", module="one more PortLine and a half; plastic and ten steel furnaces not drawn")
stage("C1", "The great copper field: 7.6 million, held long before it is wanted", "P2 M3", 1.5, "copper=30", "power=8", "copper-for-good", "land-cleared", where="922,-247; the arm of P1 has stood since hour 5", module="make_eastcopper.py's mine and belt, on ground that is ours")
stage("M8b", "The second far oil, the next iron field, five times the coal", "M2 R1", 1.3, "iron=30 coal=52", "power=6", "", "land-cleared robots-many", where="-202,-618 (4.6M); 460,-224")
stage("W1", "Steam at the new coal: 34 boilers, 67 engines", "M8b", .4, "power=60", "coal=15", "", "land-cleared", where="460,-224", module="not drawn. The kit's reactor has forty megawatts, and every port idles at fifty kilowatts: 500 of them are 25")
stage("PI", "Five hundred ports idling", "P2 W1", .1, "", "power=25", "", "", where="everywhere")
stage("M4", "Rocket parts on plain machines: structures, blue circuits, rocket fuel, 0.3 a second each", "M3 W1", 1, "lds=.3 pu=.3 rf=.3", "iron=11 copper=18 coal=1.5 crude=60 power=6", "processing-units modules", "acid lubricant", research=1000, where="170..316, 92..245; its own seven wells", module="BlueCircuits, Structures, RocketFuel, Refinery3: 0.37, 0.3 and 0.3 a second measured on M1's base with M3, put down free")
stage("M5a", "The fuel works: uranium and cells for the kit's reactors, whose own 100 are gone by hour 12", "M4", .8, "cells=.01", "power=3", "cells", "acid lubricant", research=150, where="uranium 418,96; acid from M4's at 296,150 along row 151", module="Spine's uranium works; our way there drawn (make_m5a.py). Four centrifuges to be made by hand of a bench")
stage("M5", "Lasting power: four reactors", "M5a", 4, "power=480", "power=2", "nuclear", "cells", research=800, where="443,63, by the eastern lake", module="Spine's plant: 4 reactors, 48 exchangers, 96 turbines, 196 heat pipes, some 21,000 plates and parts for its first half")
stage("M6", "First silo, white science, the first freighter", "M4 M8b", 2, "white=.5 launch=.0064", "lds=.28 pu=.28 rf=.28 power=3", "silo freighters space", "processing-units robots-many", launches=33, research=3000, where="286,178", module="Silo (drawn in m4.fk); Spine's Lantern (261 floor, 7 launches) and Swallow (908 floor, 24), two starter packs. Floor is steel, 20 a piece: 20,000 for both, 6 a second out of 48 furnaces for an hour. Four productivity modules in the silo: 43 of each part a launch, one in 156 s: 1.5 hours")
stage("M7", "Vulcanus", "M6", 4, "metal=.6 tungsten=.3", "", "foundries tungsten", "freighters space", launches=30, research=1000, where="Spine's site, 4,-85", module="Spine's works put down free: 36 packs a minute, 18 launches and the silo's parts")
stage("M8", "Fulgora", "M6", 4, "electro=.29 holmium=.6", "", "em-plants superconductor holmium-known", "freighters space", launches=30, research=1000, where="Spine's site, -46,-104", module="Spine's works put down free: 17 packs a minute, 24 launches and the silo's parts")
stage("M9", "Gleba", "M6", 5.6, "agri=.5 carbonfibre=.4", "", "biolab-eggs bioflux carbon-known", "freighters space", launches=30, research=1500, where="its own", module="served by the one freighter too: its trips take minutes, its loads hours of launching")
stage("M10", "Home rebuilt with foundries and plants: purple and yellow for the first time, 60 of each pack", "M7 M8 M8b M5", 2.5, "iron=50 copper=45 lds=.8 pu=1.17 rf=.8 launch=.016 red=.5 green=.5 blue=.5 purple=1 yellow=1 white=.5 steel=5 crude=276 military=.5", "iron=39 copper=42 stone=2.5 crude=220 coal=48 power=172", "four-silos beacons electric-furnaces pumpjack-modules", "foundries em-plants modules nuclear", launches=10, research=1500, where="beside the silos; the bus's south", module="LowDensity (0.85/s measured), 2 x Processors, RocketFuel, four silos: benched together, 58 launches an hour on 13 iron, 21 copper and 140 crude a second")
stage("M11", "Biolabs", "M9 M10", .7, "lab=1", "power=20", "biolabs", "biolab-eggs modules", research=4500, where="where the labs were")
stage("M12", "A ship for Aquilo, and Aquilo", "M11", 3.5, "cryo=.4 lithium=.8 quantum=.55 power=100", "pu=.2", "quantum fusion", "foundries em-plants carbon-known holmium-known four-silos", launches=70, research=10000, where="Spine's site at 0,0; brine at 79..92, 2..17", module="FusionPlant (100 MW measured), Quantum<6> (414 in the first 12 minutes on the bench); Spine's works with brine to spare: 24 packs a minute, 31 launches and concrete, silo. Lithium only with speed-2 modules and four beacons at each of three brine wells")
stage("M13", "The ship's research", "M12", 2, "", "", "railgun edge-known", "biolabs quantum", research=12500, where="the biolabs")
stage("B2", "The shipyard: Ram built and loaded", "M13", 2, "", "lds=.61 pu=.61", "ram", "railgun fusion four-silos", launches=410, where="over Nauvis", module="Ram: 3,780 floor, 20 railguns; its own power, fluids and ammunition not drawn")
stage("B1", "The voyage", "B2", 2, "", "", "THE-EDGE", "ram edge-known", mark="e", where="Fulgora, Aquilo, the edge", module="flown whole from Nauvis: 86.5 minutes, 2 of 2 without a loss, on stand-ins S1 to S6")
# Ground each stage builds on at home, thousands of cells (F1 to M1 measured at 24; the rest by the boxes of its modules, good to a factor of two)
GROUND = {"F2": 5, "F3": 2, "F4": 4, "F5": 3, "F6": 7, "M1": 14, "L1": 4, "R1": 3, "P1": 1, "M2": 1, "M3": 20, "O1": 6, "P2": 5, "C1": 14, "M4": 20, "M5a": 5, "M5": 12, "M8b": 20, "M6": 4, "M10": 30, "M11": 4}
SURPLUS = (5, 10)      # land held over ground built on, a figure to size the port lines by, not a law: what counts is that the next field and the next stage already lie inside our ground (notes/lessons.md, Why the late game choked)
KIT_LAND, PER_PORT = 57, 4.4      # thousand cells: held by the kit's ten ports; brought by each more in arms, a port only where it brings sixty cells of 8 x 8 (land4_bench, 77 ports to hour 6; 2.8 as a solid grid, land3_bench). Arms go over ground nobody has seen: they want a radar ahead
# Copper ore. What a field gives as plates: as it lies until M7's big drills, twice that and a half after. The bill: 3,000 plates a launch (fifty units at 40, fifty structures at 20), 12 a unit of research, 83 with purple and yellow (halved by biolabs), 500,000 for everything built.
FIELDS = {"F2": 400, "M3": 1300, "C1": 7600}      # thousands
def copper(end):
    """(hour, plates asked for by then, plates the fields held could have given), thousands."""
    out = []
    for s in sorted(S, key=lambda s: end[s["id"]]):
        t = end[s["id"]]; big = t > end["M7"]
        ask = sum(3 * o["launches"] + o["research"] * (.0415 if end[o["id"]] > end["M11"] else .083 if end[o["id"]] > end["M10"] else .012) for o in S if end[o["id"]] <= t + 1e-6) + 500 * min(1, t / end["M10"])
        out.append((t, ask, sum(v for k, v in FIELDS.items() if end[k] <= t + 1e-6) * (2.5 if big else 1)))
    return out
def land(end):
    """(hour, stage, land held, ground built on), thousand cells, at each stage's end."""
    rate = [(end[s["id"]], s["gives"]["port"] * 3600) for s in S if "port" in s["gives"]]
    return [(end[s["id"]], s["id"], min(SURPLUS[1] * sum(GROUND.values()), KIT_LAND + PER_PORT * sum((end[s["id"]] - b) * r for b, r in rate if b < end[s["id"]])), sum(v for k, v in GROUND.items() if end[k] <= end[s["id"]] + 1e-6)) for s in sorted(S, key=lambda s: end[s["id"]])]
# planet packs over the whole bill, in units (lab/endgame.py), and how many of them are used before biolabs, which take half a pack a unit
NEED = {"metal": (9000, 0), "electro": (8500, 0), "agri": (14300, 2000), "cryo": (5500, 0)}
# Coal made into oil (after Vulcanus, 500 units): a refinery burns 2 coal a second and is worth 11.5 crude; M10 has 24 of them.
# Oil. A well gives its yield (100% = 10 crude a second) and loses 12% of what is left in an hour of pumping, down to 2 a second; measured on home's three wells. Fields: when a stage has them, what they start with, how many wells.
WELLS = {"F6": (27, 3), "O1": (98, 7), "M8b": (153, 11)}
ONCE = set()
WHILE = {"M6": {"iron": 30, "copper": 3, "power": 4}}      # drawn only while the stage runs: the floor of the station and the freighter                          # stages whose crude is drawn only while they run
def oil(end, step=.05):
    """Hours in which the wells give less than what is asked: (from, to, worst gap, asked then). Crude in `gives` is steady (coal made into oil), WELLS run down as they are pumped."""
    t, left, bad = 0, {k: 1.0 for k in WELLS}, []
    while t < max(end.values()):
        on = [k for k in WELLS if end[k] <= t]; cap = {k: max(WELLS[k][0] * left[k], 2 * WELLS[k][1]) for k in on}
        ask = sum(s["draws"].get("crude", 0) for s in S if (end[s["id"]] <= t if s["id"] not in ONCE else s["start"] <= t < end[s["id"]])) - sum(s["gives"].get("crude", 0) for s in S if end[s["id"]] <= t)
        full = sum(cap.values()); use = min(1, max(ask, 0) / full) if full else 0
        for k in on: left[k] *= 1 - .12 * use * step
        if ask > full * 1.05 + 1e-6:
            if bad and abs(bad[-1][1] - t) < step * 1.5: bad[-1][1] = t + step; bad[-1][2] = max(bad[-1][2], ask - full); bad[-1][3] = ask
            else: bad.append([t, t + step, ask - full, ask])
        t += step
    return bad, {k: max(WELLS[k][0] * left[k], 2 * WELLS[k][1]) for k in WELLS}
# power (MW) up to M4 is measured: 14.5 with everything of M3 and M4 at work, some 6 more while the robots build
CELLS = 12                              # the hour by which the kit's 100 fuel cells are burnt (24 gone at 5.2, 6 an hour then, some 13 once M4 runs)
PACKS = "red green blue purple yellow military white metal electro agri cryo".split()
def check():
    at, have, flow, holes, end = {}, {}, defaultdict(float), [], {}
    for s in S:
        for a in s["after"]:
            if a not in end: holes.append(f"{s['id']} comes after {a}, which is not before it")
        s["start"] = max([end[a] for a in s["after"]] or [0]); end[s["id"]] = s["start"] + s["hours"]
    for s in sorted(S, key=lambda s: end[s["id"]]):
        for n in s["needs"]:
            if n not in have: holes.append(f"{s['id']} ({s['name']}) needs `{n}`, and nothing before it gives that")
            elif end[have[n]] > s["start"] + 1e-6 and have[n] not in s["after"]: holes.append(f"{s['id']} needs `{n}` from {have[n]}, which ends later than {s['id']} starts")
        for k, v in s["gives"].items(): flow[k] += v
        for k, v in s["draws"].items():
            flow[k] -= v
            if k == "crude": continue      # oil() looks at it hour by hour
            if flow[k] < -1e-6: holes.append(f"{s['id']} ({s['name']}): {k} is short by {-flow[k]:.2g} a second from hour {end[s['id']]:.1f}")
        for k, v in WHILE.get(s["id"], {}).items():
            if flow[k] < v: holes.append(f"{s['id']} ({s['name']}): {k} is short by {v - flow[k]:.2g} a second while it runs")
        for n in s["has"]: have.setdefault(n, s["id"])
    # rockets: what has been asked for by the end of a stage against what the silos standing could have sent by then
    rate = [(end[s["id"]], s["gives"]["launch"]) for s in S if "launch" in s["gives"]]
    for s in sorted(S, key=lambda s: end[s["id"]]):
        if not s["launches"]: continue
        t = end[s["id"]]; asked = sum(o["launches"] for o in S if end[o["id"]] <= t + 1e-6); sent = sum((t - max(b, 0)) * 3600 * r for b, r in rate if b < t) + (s["launches"] if s["id"] == "M6" else 0)
        if asked > sent + 1: holes.append(f"{s['id']} ({s['name']}): {asked} launches asked for by hour {t:.1f}, and the silos can have sent {sent:.0f}")
    # research: units asked for by the end of a stage against what the labs standing could have done by then (lab: units a second, 60 s each: a plain lab does 1/60)
    lab = [(end[s["id"]], s["gives"]["lab"]) for s in S if "lab" in s["gives"]]
    for s in sorted(S, key=lambda s: end[s["id"]]):
        t = end[s["id"]]; asked = sum(o["research"] for o in S if end[o["id"]] <= t + 1e-6); can = sum((t - b) * 3600 * r for b, r in lab if b < t)
        if s["research"] and end[s["id"]] > 3.2 and asked > can * 1.02: holes.append(f"{s['id']} ({s['name']}): {asked:,} units of research asked for by hour {t:.1f}, and the labs can have done {can:,.0f}")
    last = end["M13"]
    for k, (n, early) in NEED.items():
        need = early + (n - early) / 2; got = sum((last - end[s["id"]]) * 3600 * s["gives"][k] for s in S if k in s["gives"])
        if need > got: holes.append(f"{k} packs: {need:,.0f} wanted by hour {last:.1f} with biolabs, and {got:,.0f} can have been made")
    if end["M5a"] > CELLS: holes.append(f"the kit's fuel cells are gone by hour {CELLS}, and the fuel works stand at {end['M5a']:.1f}")
    for a, b, gap, ask in oil(end)[0]: holes.append(f"crude: from hour {a:.1f} to {b:.1f} the wells fall short of the {ask:.0f} a second asked for, by {gap:.0f} at worst")
    for t, i, held, used in land(end):
        if t > end["P1"] + 1 and held < SURPLUS[0] * used: holes.append(f"land: {held:,.0f} thousand cells held at hour {t:.1f} ({i}), {held / used:.1f} times the {used} built on; {SURPLUS[0]} is the least")
    for t, ask, can in copper(end):
        if t < end["M1"]: continue
        if ask * 2 > can: holes.append(f"copper: {ask:,.0f} thousand plates used by hour {t:.1f}, and the fields held give {can:,.0f}: less than twice"); break
    done, launch = sum(s["research"] for s in S), sum(s["launches"] for s in S)
    if done < 31000: holes.append(f"research: the stages do {done:,} units, the bill is 31,000: {31000 - done:,} have no stage")
    return holes, end, flow, launch, done
if __name__ == "__main__":
    holes, end, flow, launch, done = check(); f = lambda d: ", ".join(f"{k} {v:g}" for k, v in d.items()) or "-"
    out = ["# The whole run, in one sketch", "", "Written by `sketch.py`, which holds the data and checks it. Rates are items a second. **Bold ids have been played or measured**; the rest are estimates, good to a factor of two.", "",
           "| | stage | hours | gives | draws | opens | launches | research | where | modules drawn |", "|---|---|---|---|---|---|---|---|---|---|"]
    for s in S:
        i = f"**{s['id']}**" if s["mark"] == "m" else s["id"]
        out.append(f"| {i} | {s['name']} | {s['start']:.1f} to {end[s['id']]:.1f} | {f(s['gives'])} | {f(s['draws'])} | {' '.join(s['has'])} | {s['launches'] or ''} | {s['research'] or ''} | {s['where']} | {s['module']} |")
    out += ["", f"**It ends at hour {max(end.values()):.0f}** with {launch} launches and {done:,} units of research.", "", f"## Holes the check finds: {len(holes)}", ""] + ([f"- {h}" for h in holes] or ["None: every stage's needs are given by one before it, and no flow runs short."])
    out += ["", "## Land and copper", "", "Ground taken before biters settle on it is cheap, and later it is not: so land is taken ahead of what will be built. Five to ten times what is built on is the figure the port lines are sized by. Copper: the plates used so far against what the fields inside our ground can give.", "", "| hour | after | land held, thousand cells | built on | times | copper used, thousand plates | the fields give |", "|---|---|---|---|---|---|---|"]
    out += [f"| {t:.1f} | {i} | {h:,.0f} | {u} | {h / max(u, 1):.1f} | {a:,.0f} | {c:,.0f} |" for (t, i, h, u), (_, a, c) in zip(land(end), copper(end)) if t >= end["M1"]]
    open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "SKETCH.md"), "w").write("\n".join(out) + "\n"); print("\n".join(out[-(len(holes) + 5):]))

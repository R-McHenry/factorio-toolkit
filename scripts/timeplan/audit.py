"""A plan checked without the program that made it: every step replayed from the game's facts and what
the timetable says was run, crafted, dug and put down. Uses no solver and no figure of the program: the
crafts, power and productivity of each machine come from the toolkit's ``machine_work`` (SPEC A2),
recipes from the catalog, technologies from the game's data. ``audit(timetable)`` gives the rules a
plan breaks; a plan is shown only where there are none.

The rules: a technology opens only after those before it, its science or its trigger done; no recipe,
machine or module before its technology; no more machines, modules and beacons at work than stand; a
module only where the machine and the recipe take it; no stock below nothing; power, fuel, and hands
for what machines move beyond their own; the player's time and crafting time; hands and robots enough for what is
put down, the way they fly no shorter than the base asks, roboports to charge them; mines and rounds for the biters its pollution
sends (what they cost is ``attacks.py``'s rule, held against fights in the game); belts for what is carried
where the plan counts that; the goal in store at the end.
"""
from __future__ import annotations

import os
from collections import Counter

from fk.api import (Catalog, game_facts, machine_work, module_effects, tech_cost, technologies)

from scripts.ways import SIDES, layouts, together

from . import attacks

#: how far a figure may be off, as a share: what the solver itself is exact to
SLACK = 3e-4
#: what the plan's assumptions are, in the audit's own words (``world.py`` has the program's)
FED = {"hand-fed drill": "burner-mining-drill", "hand-fed furnace": "stone-furnace"}
TEND, WOOD, SUN_SHARE, WALK = 0.05, 4.0, 0.7, 8.9 * 50
#: a building robot: tiles a second, MJ a tile, MW in the air; MW a roboport gives; things times tiles of way that take a
#: roboport more; a robot put in
FLY, TILE_MJ, AIR_MW, PORT_GIVES, PORT_WAY, ROBOT_IN = 3.6, 0.005, 0.003, 1.0, 85_000, 0.02
_DATA = {}


class _Game:
    def __init__(self):
        self.cat, self.f, self.techs = Catalog.load(), game_facts(), technologies()
        self.opened = {}
        for t in self.techs.values():
            for r in t.unlocks:
                self.opened.setdefault(r, set()).add(t.name)


def _game() -> _Game:
    key = os.environ.get("FK_PACK") or ""
    if key not in _DATA:
        _DATA[key] = _Game()
    return _DATA[key]


def audit(plan, *, slack=SLACK) -> dict:
    """{rule broken: by how much, as a share}, empty for a plan that holds. ``plan``: a timetable
    (``scripts.timeplan.Timetable.data``, or the JSON file's)."""
    g, bad = _game(), {}
    cat, ents, fluid = g.cat, g.f["entities"], g.cat.is_fluid

    def rule(words, by, size=1.0):
        share = by / max(size, 1e-9)
        if share > slack:
            bad[words] = max(bad.get(words, 0.0), share)
    start = plan["start"]
    stands = Counter(start["machines"])
    stock = Counter(start["stock"])
    known = set(start["technologies"])
    at_war, smoked, gone_by = plan.get("nests") is not None, start.get("polluted", 0.0), start.get("seconds", 0.0)     # made so far
    unarmed = 0.0
    foul = attacks.enemies()["machines"] if at_war else {}
    made, learned = Counter(), Counter()
    given, here = Counter(), Counter()          # the plan starts with what there is, no more
    for k, n in start.get("given", start["machines"]).items():
        given[k.partition(" on ")[0]] += n
    for k, n in stands.items():
        here[k.partition(" on ")[0]] += n
    for k, n in here.items():
        rule(f"more {k} at the start than there are", n - given[k], given[k] + 1)
    place, beside, small = plan["place"], plan["beside"], plan["small"]
    hands_on = 1.0 if plan.get("hands", True) else 0.0          # a run without a player: robots do it all
    belt, hand = small["belt"], small["inserter"]
    for n, kind in ((belt, "transport-belt"), (hand, "inserter"), (small["fast"], "inserter")):
        if n in ents and ents[n]["type"] != kind:
            bad[f"{n} is no {kind}"] = 1.0
    hand_speed = g.f["character"]["mining_speed"]
    by_hand = set(g.f["character"]["crafting_categories"])

    def bonus(word):
        return sum(g.techs[t].effects.get(word, 0.0) for t in known)

    def opened(recipe):
        return cat.recipe(recipe).get("enabled", True) and recipe not in g.opened \
            or bool(g.opened.get(recipe, set()) & known)

    def machine_of(kind):
        name = kind.partition(" on ")[0]
        return FED.get(name, name)

    def item_of(kind):
        name = machine_of(kind)
        return (cat.entity(name).get("placed_by") or [name])[0] if cat.has_entity(name) else name

    def tiles_of(kind):
        """The ground of a machine with a strip for inserters and belts on two sides, of a beacon."""
        name = machine_of(kind)
        if name not in ents or ents[name]["type"] in ("inserter", "transport-belt", "construction-robot"):
            return 0.0
        w, h = cat.size(name)
        return w * (h + (0 if ents[name]["type"] == "beacon" else 2 * SIDES))

    def open_tech(t):
        for p in g.techs[t].prerequisites:
            if p not in known:
                bad[f"{t} opens before {p}"] = 1.0
        trig = g.techs[t].trigger
        if trig is None:
            need = tech_cost(t).count
            rule(f"{t} is not researched in time", need - learned[t], need)
            return
        many = float(trig.get("count") or 1)
        if trig.get("type") == "mine-entity":
            things = [x for e in trig["entities"] for x in (g.f["resources"].get(e) or {}).get("results", ())]
        else:
            things = [trig.get("item") or trig.get("fluid")]
        rule(f"{t}: what triggers it is not made in time", many - max([made[x] for x in things] or [0]), many)

    for t, step in enumerate(plan["steps"]):
        for x in step["opens"]:
            open_tech(x)
        known |= set(step["opens"])
        dt = step["length"]
        flow, gross, busy = Counter(), Counter(), Counter()
        power = start["power"] * dt                             # MJ
        heat = hands = player = 0.0
        built = charged = 0.0                                   # things robots put down, MJ roboports gave them
        moved = more_belts = smoke = 0.0
        ground = sum(n * tiles_of(k) for k, n in stands.items())
        fast = [cat.inserter_throughput(n) for n in (hand, small["fast"]) if n == hand
                or n in ents and (start["machines"].get(n) or start["stock"].get(n) or opened(n))]
        for run in step["runs"]:
            recipe, kind, secs = run["recipe"], run["machine"], run["seconds"]
            name = machine_of(kind)
            busy[kind] += secs
            mods = [m for m, n in (run.get("modules") or {}).items() for _ in range(round(n))]
            near = run.get("beacons")
            for m in mods:
                busy[m] += secs
            reach = {}
            if near:
                w, h = cat.size(name)
                if not any(near["layout"] == lay and abs(near["reach"] - r) + abs(near["share"] - share) < 1e-6
                           for lay, r, share in layouts(w, h, near["beacon"])):
                    bad[f"a beacon layout that is none: {near['layout']}"] = 1.0
                busy[near["beacon"]] += near["share"] * secs
                force = together(near["reach"], near["beacon"])
                if sum(near["modules"].values()) > ents[near["beacon"]]["module_slots"]:
                    bad["more modules than a beacon holds"] = 1.0
                for m, n in near["modules"].items():
                    busy[m] += n * near["share"] * secs
                    for e, v in module_effects(m).items():
                        if v > 0 and e not in ents[near["beacon"]]["allowed_effects"]:
                            bad[f"{m} in a beacon"] = 1.0
                        reach[e] = reach.get(e, 0.0) + n * force * v
                power -= ents[near["beacon"]]["energy_w"] / 1e6 * near["share"] * secs
            # power made, and things carried
            by = {"steam power": "steam-engine", "sun": "solar-panel", "belt": belt,
                  "pump water": "offshore-pump", "fly": "construction-robot", "fell": "construction-robot", "charge": "roboport"}.get(recipe, recipe[5:] if recipe.startswith("move ") else kind)
            if kind != by:
                bad[f"{kind} on {recipe}"] = 1.0
            if recipe in ("fly", "fell"):
                air = 2 * step["trip"] / (FLY * (1 + bonus("worker-robot-speed")))
                mj = 2 * step["trip"] * TILE_MJ + air * AIR_MW
                if recipe == "fly":
                    built += secs / (air + 1 + 2 * mj)
                else:                                           # a tree taken away gives four wood
                    flow["wood"] += 4 * secs / (air + 1 + 2 * mj)
                    gross["wood"] += 4 * secs / (air + 1 + 2 * mj)
                charged -= mj * secs / (air + 1 + 2 * mj)
                continue
            if recipe == "charge":
                charged += PORT_GIVES * secs
                power -= (PORT_GIVES + ents["roboport"]["energy_w"] / 1e6) * secs
                continue
            if recipe == "steam power":
                power += ents["steam-engine"]["power_output_w"] / 1e6 * secs
                smoke += (g.f["steam_per_s"]["steam-engine"] / g.f["steam_per_s"]["boiler"] * foul.get("boiler", 0) / 60 * secs)
                heat -= (g.f["steam_per_s"]["steam-engine"] / g.f["steam_per_s"]["boiler"]
                         * ents["boiler"]["energy_w"] / 1e6 / (ents["boiler"].get("effectivity") or 1) * secs)
                continue
            if recipe == "sun":
                noon = (cat.entity("solar-panel").get("energy") or {}).get("output_w") or 60000.0
                power += noon / 1e6 * SUN_SHARE * secs
                continue
            if recipe.startswith("move "):
                hands += cat.inserter_throughput(recipe[5:]) * secs
                watts = machine_work(recipe[5:]).power_w
                power -= watts / 1e6 * secs
                continue
            if recipe == "belt":
                more_belts += cat.belt_throughput(belt) * secs
                continue
            if recipe == "pump water":
                flow["water"] += 1200.0 * secs
                continue
            # a machine at work
            real = recipe if cat.has_recipe(recipe) and not recipe.startswith(("T:", "dig ", "pump ")) else None
            work = machine_work(name, real, modules=mods, reach=reach)
            if len(mods) > int(ents[name].get("module_slots") or 0):
                bad[f"more modules than a {name} holds"] = 1.0
            for m in set(mods):
                if machine_work(name, real, modules=[m]) == machine_work(name, real):
                    bad[f"{m} does not go into a {name} on {recipe}"] = 1.0
            speed, more = work.speed, work.productivity
            if real is not None:
                if not opened(real):
                    bad[f"{recipe} runs before its technology"] = 1.0
                cats = (g.f["recipes"].get(real) or {}).get("categories") or [cat.recipe(real).get("category")]
                if not set(cats) & set(ents[name].get("crafting_categories") or ()):
                    bad[f"{name} does not craft {recipe}"] = 1.0
                per = float(cat.recipe(real)["energy"])
                takes, plain = cat.recipe_rates(real, per)
                extra = cat.bonus_rates(real, per)
                gives = {x: v + more * extra.get(x, 0.0) for x, v in plain.items()}
            elif recipe.startswith("T:"):
                tech = recipe[2:]
                if tech in known or any(p not in known for p in g.techs[tech].prerequisites):
                    bad[f"{tech} is researched out of turn"] = 1.0
                per, takes = float(tech_cost(tech).time), dict(tech_cost(tech).packs)
                speed += (ents[name].get("researching_speed") or 1.0) * bonus("laboratory-speed")
                gives = {recipe: 1.0 + more}
            else:                                               # dug or pumped
                x = recipe.split(" ", 1)[1]
                if " on " in kind and kind.partition(" on ")[2] != x:
                    bad[f"{kind} digs {x}"] = 1.0
                row = min((r for r in g.f["resources"].values() if x in r["results"]),
                          key=lambda r: (bool(r.get("required_fluid")), r["mining_time"]))
                if row["category"] not in ents[name]["resource_categories"]:
                    bad[f"{name} does not dig {x}"] = 1.0
                more += bonus("mining-drill-productivity-bonus")
                per = float(row["mining_time"])
                takes = {row["required_fluid"]: row["fluid_amount"] / 10} if row.get("required_fluid") else {}
                if takes and not bonus("mining-with-fluid") and any(
                        "mining-with-fluid" in q.effects for q in g.techs.values()):
                    bad[f"{x} is dug before its technology"] = 1.0
                gives = {x: (10.0 * plan["well"] / 100 if row.get("fluid_results") else 1.0) * (1 + more)}
            crafts = speed / per
            things = sum(v for x, v in takes.items() if not fluid(x)) \
                + sum(v for x, v in gives.items() if not fluid(x) and not x.startswith("T:"))
            part = 1.0
            if real is not None and kind not in FED or recipe.startswith("T:"):
                most = SIDES * cat.size(name)[0] * max(fast)
                part = min(1.0, most / max(1e-12, crafts * things))
                own = dict(beside.get(kind, {})).get(hand, 0) * cat.inserter_throughput(hand)
                hands -= max(0.0, crafts * part * things - own) * secs
            for x, v in takes.items():
                flow[x] -= v * crafts * part * secs
            for x, v in gives.items():
                if x.startswith("T:"):
                    learned[x[2:]] += v * crafts * part * secs
                else:
                    flow[x] += v * crafts * part * secs
                    gross[x] += v * crafts * part * secs
            moved += crafts * part * things * secs
            if name in foul:
                dirt = sum(module_effects(m).get("pollution", 0.0) for m in mods) + reach.get("pollution", 0.0)
                smoke += foul[name] / 60 * work.consumption * max(0.2, 1 + dirt) * part * secs
            drain = (ents[name].get("drain_w") or 0.0) if work.power_w else 0.0
            power -= ((work.power_w - drain) * part + drain) / 1e6 * secs
            heat -= work.fuel_w / 1e6 * part * secs
            if kind in FED:
                player += TEND * secs
        # the player
        crafting = 0.0
        for recipe, secs in step["crafts"].items():
            crafting += secs
            if not opened(recipe):
                bad[f"{recipe} is crafted by hand before its technology"] = 1.0
            facts = g.f["recipes"].get(recipe) or {}
            if not by_hand & set(facts.get("categories") or [cat.recipe(recipe).get("category")]) \
                    or facts.get("hidden_from_player_crafting"):
                bad[f"{recipe} is no recipe for hands"] = 1.0
            takes, gives = cat.recipe_rates(recipe, 1.0)
            for x, v in takes.items():
                flow[x] -= v * secs
            for x, v in gives.items():
                flow[x] += v * secs
                gross[x] += v * secs
        faster = 1 + bonus("character-mining-speed")
        for x, secs in step["digs"].items():
            player += secs
            each = WOOD if x == "wood" else hand_speed / min(
                float(r["mining_time"]) for r in g.f["resources"].values()
                if x in r["results"] and not r.get("required_fluid"))
            flow[x] += each * faster * secs
            gross[x] += each * faster * secs
        for x, n in step["burns"].items():
            flow[x] -= n
            heat += n * g.f["fuels"][x]["fuel_value_j"] / 1e6
        plain = {ents[x]["type"]: x for x in small.values() if x in ents and x != small["fast"]}
        for x, n in (step.get("uses") or {}).items():           # a better one in store, put down as the plain one
            kind = ents.get(x, {}).get("type")
            if kind not in plain or kind == "inserter" and ents[x].get("energy_source") != "electric":
                bad[f"{x} stands in for nothing"] = 1.0
                continue
            flow[x] -= n
            flow[plain[kind]] += n
        # what is at work against what stands, all through the step
        for k, secs in busy.items():
            rule(f"more {k} at work than stand", secs - stands[k] * dt, stands[k] * dt + 1)
        laid = sum((step.get("lays") or {}).values())
        player += place * laid
        if at_war:
            smoked, gone_by = smoked + smoke, gone_by + dt
            evo, share = attacks.evolution(gone_by, smoked), attacks.reaching(gone_by, smoked, plan["nests"])
            rule("the enemy evolves further than the plan says", evo - step["evolution"] - 0.012, 1.0)
            rule("more pollution reaches the nests than the plan says", share - 1.035 * step["reaches"] - 0.0025, 1.0)
            come = smoke * share * attacks.attackers(evo) / max(1.0, dt) * 60
            rule("fewer come together than the plan says", 0.78 * step["group"] - attacks.party(come), step["group"])
            rule("attackers are not stopped", smoke * step["reaches"] - 1000 * sum(step["guards"].values()), smoke * step["reaches"] + 1)
            for x, n in step["guards"].items():
                if x not in attacks.WEAPONS:
                    bad[f"{x} stops nobody"] = 1.0
                    continue
                for y, used in attacks.bill(x, step["evolution"], known, step["group"]).items():
                    laid -= 1000 * n * used if y == "laid" else 0.0
                    flow[y] -= 1000 * n * used if y != "laid" else 0.0
                if x != attacks.MINES and not (opened(attacks.TURRET) or stock[attacks.TURRET] > 0):
                    unarmed += 1000 * n
                    rule("rounds are shot before there is a turret", unarmed - 0.2, 1.0)        # a fifth of a unit of pollution is dust
        flow["roboport"] -= built * step.get("trip", 0.0) / PORT_WAY
        carried = sum(n * dict(beside.get(k, {})).get(belt, 0) for k, n in stands.items())
        for k, n in step["puts"].items():
            flow[item_of(k)] -= n
            for x, v in beside.get(k, {}).items():
                flow[x] -= v * n
            laid -= ROBOT_IN * n if k == "construction-robot" else n * (1 + sum(beside.get(k, {}).values()))
        rule("more is put down than hands and robots do", -laid - built, built + 1)
        rule("robots fly on less than roboports give", -charged, built + 1)
        if "trip" in step:                                      # the mean way from the middle of a square, 4 times the ground
            rule("robots fly further than the plan says", (plan.get("trip") or max(30.0, 0.383 * (4 * ground) ** 0.5))
                 - 1.03 * step["trip"], step["trip"])
        for x, v in flow.items():
            stock[x] += v
        for x in set(flow):
            made[x] += gross[x]                     # numbers have eight places: a millionth of all made,
            dust = max(1.0 if fluid(x) else 0.01, 1e-6 * made[x])   # a hundredth of an item, is no lack
            rule(f"{x} runs short", -stock[x] - dust, gross[x] + 1)
        stands.update(step["puts"])
        used = sum(v for v in busy.values()) * 0.01 + 1
        rule("power runs short", -power, used)
        rule("fuel runs short", -heat, used)
        rule("inserters move too little", -hands, 10 * dt)
        rule("the player has no time left", player - dt * hands_on, dt)
        rule("the player crafts more than there is time for", crafting - dt * hands_on, dt)
        if step.get("way"):
            rule("belts carry too little", moved * step["way"] - more_belts
                 - carried * cat.belt_throughput(belt) * dt - WALK * dt * hands_on, WALK * dt * 10)
            # the mean way from the middle of a factory of the size that stands, half at each end
            rule("things are carried further than the plan says",
                 0.5 * 2 / 3 * (max(1.0, ground) / 2) ** 0.5 - 1.03 * step["way"], step["way"])
    for x in plan["opens_at_the_end"]:
        open_tech(x)
    known |= set(plan["opens_at_the_end"])
    for x in plan["learn"]:
        if x not in known:
            bad[f"{x} is not researched at the end"] = 1.0
    for x, n in plan["goal"].items():
        rule(f"the goal: {x} falls short", n - stock[x], n)
    total = sum(s["length"] for s in plan["steps"]) / 60
    rule("the minutes do not add up", abs(total - plan["minutes"]), plan["minutes"])
    return bad

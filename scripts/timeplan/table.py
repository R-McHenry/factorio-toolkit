"""A timetable in words: when the goal is met, what to build next, and for each stretch of time what is
learned, what is put down and how many machines run on what. Reads the plain data of a plan, no solver."""
from __future__ import annotations

from collections import Counter

from . import attacks

STRETCHES = 8                  # how many stretches of time a table has
SHOWN = 10                      # kinds of work named in a stretch; the rest are counted


def clock(seconds) -> str:
    """12:05, or 2:03:20 over an hour."""
    s = int(round(seconds))
    h, m, s = s // 3600, s // 60 % 60, s % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def many(n) -> str:
    """A number of machines: whole from ten on, one place below."""
    return f"{n:,.0f}" if n >= 9.95 else f"{n:.1f}".removesuffix(".0") if n >= 0.05 else "0"


def _mods(d) -> str:
    return "+".join(f"{n:g} {m.replace('-module', '')}" for m, n in d.items())


def _run(run) -> tuple:
    """(what is made, by what) of one line of a step's runs."""
    what = run["recipe"]
    what = "research" if what.startswith("T:") else what.removeprefix("dig ").removeprefix("pump ")
    by = run["machine"].partition(" on ")[0]
    if run.get("modules"):
        by += f" with {_mods(run['modules'])}"
    if run.get("beacons"):
        b = run["beacons"]
        by += f", beacons ({b['layout']}) of {_mods(b['modules'])}"
    return what, by


#: runs that are no machine a player sets a recipe on
_QUIET = ("move ", "belt", "steam power", "sun", "pump water", "fly", "fell", "charge")


def _join(items, many_of, limit) -> str:
    rows = [f"{many(n)} {x}" for x, n in items[:limit]]
    left = len(items) - limit
    return ", ".join(rows) + (f" and {left} more {many_of if left > 1 else many_of[:-1]}" if left > 0 else "")


def stretches(data, count=STRETCHES, every=None) -> list:
    """The steps in stretches of time: [(first step, last step), ...], cut at step ends nearest to even
    parts (or to every ``every`` minutes)."""
    ends, at = [], 0.0
    for s in data["steps"]:
        at += s["length"]
        ends.append(at)
    size = every * 60 if every else at / count
    out, first = [], 0
    for i, end in enumerate(ends):
        if end >= size * (len(out) + 1) - 0.35 * size or i == len(ends) - 1:
            if first <= i:
                out.append((first, i))
                first = i + 1
    return out


def _wrap(head, text, width=118) -> list:
    out, line = [], head
    for word in text.split(" "):
        if len(line) + 1 + len(word) > width and line.strip():
            out.append(line)
            line = " " * len(head)
        line += ("" if line.endswith(" ") else " ") + word
    return out + [line]


def _builders(data, steps, a, z) -> str:
    """How many things went down in a stretch, and by whom; "" where hands did it all and robots are none."""
    stand = Counter(data["start"]["machines"])
    for s in steps[:z]:
        stand.update(s["puts"])
    if stand["construction-robot"] < 0.5 or z < a:
        return ""
    secs = sum(s["length"] for s in steps[a:z + 1]) or 1.0
    hand = sum(sum((s.get("lays") or {}).values()) for s in steps[a:z + 1])
    things = sum(n * (0.02 if k == "construction-robot" else 1 + sum(data["beside"].get(k, {}).values()))
                 for s in steps[a:z + 1] for k, n in s["puts"].items())
    busy = sum(r["seconds"] for s in steps[a:z + 1] for r in s["runs"] if r["recipe"] in ("fly", "fell")) / secs
    return f"{many(busy)} of {many(stand['construction-robot'])} robots at work, {max(0.0, things - hand) / secs * 60:,.0f} " \
        f"things a minute" + (f"; by hand {hand / secs * 60:,.0f}" if hand / secs * 60 >= 0.5 else "")


def fought(data, a=0, z=None) -> tuple:
    """(attackers, {weapon: how many it takes}, the enemy's evolution at the end) of the steps from ``a`` to ``z``."""
    known, come, spent, evo = set(data["start"]["technologies"]), 0.0, Counter(), 0.0
    for i, s in enumerate(data["steps"]):
        known |= set(s["opens"])
        if i < a or z is not None and i > z or "evolution" not in s:
            continue
        evo = s["evolution"]
        for x, n in s["guards"].items():
            come += 1000 * n * attacks.attackers(evo)
            for y, used in attacks.bill(x, evo, known, s["group"]).items():
                spent[y] += 1000 * n * used if y != "laid" else 0.0
    return come, spent, evo


def _attacks(data, a, z) -> str:
    """Who comes in a stretch and what stops them; "" where hardly anyone does."""
    come, spent, evo = fought(data, a, z)
    if come < 1:
        return ""
    return f"{come:,.0f} attackers at evolution {evo:.2f}, stopped by " + _join([(x, n) for x, n in spent.most_common() if n >= 0.5]
                                                                              or spent.most_common(1), "kinds", 3)


def goal_words(data) -> str:
    return ", ".join([f"{n:,.10g} {x}" for x, n in data["goal"].items()] + list(data["learn"]))


def lines(data, *, seconds=None, asked=0, better=0, every=None, next_steps=None) -> tuple:
    """The whole table."""
    steps, start = data["steps"], data["start"]
    total = sum(s["length"] for s in steps)
    placed = sum(n * (1 + sum(data["beside"].get(k, {}).values())) for s in steps[:-1] for k, n in s["puts"].items())
    learned = [x for s in steps for x in s["opens"]] + data["opens_at_the_end"]
    out = [f"{goal_words(data)}: done after {clock(total)} ({placed:,.0f} things put down, "
           f"{len(learned)} technolog{'y' if len(learned) == 1 else 'ies'})"]
    swarm = sum(r["seconds"] for s in steps for r in s["runs"] if r["recipe"] == "fly")
    trips = [s["trip"] for s in steps if "trip" in s]
    who = [f"by hand, {data['place']:.3g} s a thing"] if data.get("hands", True) and any(
        s.get("lays") for s in steps) else []
    who += [f"by robots, {min(trips):,.0f}" + (f" to {max(trips):,.0f}" if max(trips) > 1.05 * min(trips) else "")
            + " tiles from the stock"] if swarm else []
    out += _wrap("  from", f"{start['from']}; " + (
        "things are put down " + " and ".join(who or ["by nobody"]) if data["place"] or not data.get("hands", True)
        else "putting things down takes no time")
        + ("" if seconds is None else f"; found in {seconds:.0f} s and checked step by step against the "
           "game's facts" + (f", {asked} other orders tried, {better} kept" if asked else
                             "; more time finds better plans (--search SECONDS)")))
    wells = any("pump crude-oil" == r["recipe"] for s in steps for r in s["runs"])
    out += _wrap("  assumes", "machines are real numbers, nothing has a place, things are where they are "
                 "wanted at once" + (" but for the belts that carry them" if any(s.get("way") for s in steps)
                                     else "") + ", ore and oil never run out" + (", no enemies" if data.get("nests") is None else "")
                 + "; beside a machine go its inserters, belts and poles" + (f"; an oil well gives {data['well'] / 10:.3g} crude oil a "
                                                     "second" if wells else ""))
    if data.get("nests") is not None:
        come, spent, evo = fought(data)
        out += _wrap("  attacks", f"{come:,.0f} biters, evolution {evo:.2f} at the end; " + (
            "stopped by " + _join([(x, n) for x, n in spent.most_common() if n >= 0.5] or spent.most_common(1), "kinds", 3) + ", made and paid for in the plan"
            if come >= 1 else "nothing to pay for") + "; " + {v: f"nests are {k}" for k, v in attacks.NESTS.items()}.get(data["nests"], f"the ground takes up {data['nests']:g} a minute")
            + "; gun turrets are counted as they fall, not the line that has to stand, nor walls")
    given = start.get("given", {})
    for name in sorted({k.partition(" on ")[0] for k in start["machines"] if " on " in k} & set(given)):
        on = [(k.partition(" on ")[2], n) for k, n in start["machines"].items() if k.startswith(name + " on ")]
        out += _wrap("  takes", f"your {many(sum(n for _, n in on))} {name} to stand on " + ", ".join(
            f"{x} ({many(n)})" for x, n in sorted(on, key=lambda r: -r[1])))
    out += ["", "build next"]
    at, shown = 0.0, 0
    for s in steps:
        if shown >= (next_steps or 6) or (next_steps is None and at > 0.12 * total and shown >= 3):
            break
        hands = Counter()
        for x, secs in s["digs"].items():
            hands[f"dig {x}"] += secs
        for x, secs in s["crafts"].items():
            hands[f"craft {x}"] += secs
        puts = [(k, n) for k, n in Counter(s["puts"]).most_common() if n >= 0.05]
        hand = [x for x, secs in hands.most_common(4) if secs >= 0.05 * s["length"]]
        words = "; ".join(x for x in (
            "learn " + ", ".join(s["opens"]) if s["opens"] else "",
            "put down " + _join(puts, "kinds", 7) if puts else "",
            "by hand " + ", ".join(hand) if hand else "") if x)
        out += _wrap(f"  {clock(at):>7} to {clock(at + s['length']):>7}", words or "let it run")
        at += s["length"]
        shown += 1
    out += ["", "timetable: l learned (when), r who builds, a who attacks, + put down, = at work at the end of the stretch: what is",
            "           made and by how many machines"]
    ends, t = [], 0.0
    for s in steps:
        t += s["length"]
        ends.append(t)
    for a, z in stretches(data, every=every):
        begin = ends[a - 1] if a else 0.0
        head = f"  {clock(begin):>7} to {clock(ends[z]):>7} "
        opens, when = [], begin
        for s in steps[a:z + 1]:
            opens += [f"{x} ({clock(when)})" for x in s["opens"]]
            when += s["length"]
        if z == len(steps) - 1:
            opens += [f"{x} ({clock(ends[z])})" for x in data["opens_at_the_end"]]
        puts = Counter()
        for s in steps[a:min(z + 1, len(steps) - 1)]:       # what goes down in the last step does nothing
            puts.update(s["puts"])
        work = {}                               # what is made -> {by what: how many machines}
        for r in steps[z]["runs"]:
            if not r["recipe"].startswith(_QUIET):
                what, by = _run(r)
                row = work.setdefault(what, Counter())
                row[by] += r["seconds"] / steps[z]["length"]
        made = [(what, [(by, n) for by, n in row.most_common() if n >= 0.05]) for what, row in
                sorted(work.items(), key=lambda x: -sum(x[1].values()))]
        made = [(what, by) for what, by in made if by]
        more = len(made) - SHOWN
        doing = "; ".join(f"{what}: " + " + ".join(f"{many(n)} {x}" for x, n in by[:3])
                          for what, by in made[:SHOWN]) + (f"; {more} more thing{'s' * (more > 1)}" if more > 0 else "")
        rows = [("l", ", ".join(opens)), ("r", _builders(data, steps, a, min(z, len(steps) - 2))), ("a", _attacks(data, a, z)), ("+", _join([(k, n) for k, n in puts.most_common() if n >= 0.05],
                                                     "kinds", 9)), ("=", doing)]
        for mark, text in rows:
            if text:
                out += _wrap(f"{head}{mark}", text)
                head = " " * len(head)
    stand = Counter({k: float(n) for k, n in start["machines"].items()})
    for s in steps[:-1]:
        stand.update(s["puts"])
    out += _wrap("  at the end stand", _join([(k, n) for k, n in stand.most_common() if n >= 0.5], "kinds", 20))
    return tuple(out)

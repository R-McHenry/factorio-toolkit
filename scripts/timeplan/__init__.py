"""A plan over time: what to mine, make, build and research, step by step, so that a goal is met soonest.

    from scripts.timeplan import plan, bare, read
    t = plan("rocket-part=100")                         # from a bare character
    t = plan("processing-unit=20000", read("here.txt")) # from what stands (scripts/timeplan/state.py)
    print("\\n".join(t.lines))                           # the timetable
    t.write("plan.json")

or ``python -m scripts.timeplan rocket-part=100``. The solver is not part of the toolkit:
``pip install highspy numpy scipy``.

**How.** The factory over time is one linear program (``program.py``): machines standing, recipes running,
hand crafting, building and research in every step, all from one stock. The order of the technologies is
found from the goal and the lengths of the steps by small moves (``order.py``); a search for a better
order, and for technologies the goal does not need but that pay, goes on as long as it is given time.
Every plan that is shown has passed ``audit.py``, which replays it from the game's facts without the
program; one that has not is a ``Misuse`` naming what it breaks, never a timetable.

**What a plan assumes** (said with every timetable): machines are real numbers, nothing has a place,
things are where they are wanted at once, ore and oil never run out, no enemies. So it is a plan to steer
by, not a promise. Belts have to be there for what is carried (``carry``): every item once, the mean way
from the middle of a factory of the size that stands.

**Who puts things down** (``robots.py``): the player's hands, a set time a thing, and construction robots, which
the plan has to make and charge. How fast they build follows from how many there are, what is researched
and how far they fly; so a base grows slowly at first and faster as the swarm does.

Left out: quality, recycling, nuclear power built by the plan, and everything from other planets.
"""
from __future__ import annotations

import dataclasses
import json
import time

from fk.api import Misuse, technologies

from . import attacks as _enemy
from .audit import audit
from .robots import FLYER
from .state import State, bare, kit, of_reading, parse, read, with_technologies
from .table import lines as _lines
from .world import ALLOW, PLACE, World, facts, needed, packs, trigger_item, units

__all__ = ["plan", "Timetable", "State", "bare", "kit", "read", "parse", "of_reading",
           "with_technologies", "audit", "goal_of", "ALLOW"]

NO_SOLVER = "the plan over time needs a solver: pip install highspy numpy scipy"
#: steps after the last technology, and the most steps the lengths are refined to
TAIL, FINEST = 6, 60


@dataclasses.dataclass(frozen=True)
class Timetable:
    """A plan that passed the audit. ``data`` is plain (the JSON file's): the goal, the start and the
    steps, each with its length, what opens, what runs (machine-seconds), what the player crafts, digs,
    burns and puts down."""
    data: dict
    seconds: float                      # what finding it took
    asked: int = 0                      # other orders the search asked about
    better: int = 0                     # how many of them were kept

    @property
    def minutes(self) -> float:
        return self.data["minutes"]

    @property
    def lines(self) -> tuple:
        return self.table()

    def table(self, *, every=None) -> tuple:
        """The timetable in words; ``every``: a stretch for each so many minutes."""
        return _lines(self.data, seconds=self.seconds, asked=self.asked, better=self.better, every=every)

    def write(self, path) -> str:
        """Keep the plan as JSON, a step on a line."""
        rest = {k: v for k, v in self.data.items() if k != "steps"}
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(rest)[:-1] + ',\n"steps": [\n'
                    + ",\n".join(json.dumps(s) for s in self.data["steps"]) + "\n]}\n")
        return path


def _short(x):
    """Plain data with its numbers to eight places, as it is audited, shown and kept."""
    if isinstance(x, dict):
        return {k: _short(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_short(v) for v in x]
    return float(f"{x:.8g}") if isinstance(x, float) else x


def goal_of(text) -> tuple:
    """A goal as written: ``rocket-part=100``, ``a=5,b=20`` or a technology's name -> ({item: how
    many}, (technologies,))."""
    from fk.api import Catalog
    cat, items, learn = Catalog.load(), {}, []
    parts = text if isinstance(text, (list, tuple)) else str(text).split(",")
    for one in parts:
        name, eq, many = str(one).strip().partition("=")
        if not eq:
            from scripts._common import tech_named
            if name not in technologies() and (cat.is_item(name) or cat.is_fluid(name)):
                raise Misuse(f"how many {name}? a goal of items is {name}=NUMBER")
            learn.append(tech_named(technologies(), name)[0])
            continue
        if not (cat.is_item(name) or cat.is_fluid(name)):
            import difflib
            near = difflib.get_close_matches(name, [r["name"] for r in cat.recipes()], 3)
            raise Misuse(f"no item {name}" + (f": did you mean {', '.join(near)}?" if near else ""))
        try:
            items[name] = float(many)
        except ValueError:
            raise Misuse(f"{name}={many}: how many is a number") from None
        if not 0 < items[name] < float("inf"):
            raise Misuse(f"{name}={many}: how many is above 0")
    return items, tuple(learn)


# -- technologies the goal does not need ----------------------------------------------------------------

def flies(f, t) -> bool:
    """A technology that gives construction robots, or makes them faster."""
    return FLYER in f.techs[t].unlocks or "worker-robot-speed" in f.techs[t].effects


def guards(f, t) -> bool:
    """A technology that gives mines or better rounds."""
    return any(x in f.techs[t].unlocks for x in _enemy.WEAPONS)


def helpers(need, state, allow, without, goal, learn, nests="far") -> dict:
    """{technology: its raw cost with all it needs beside the goal's own, as a share of what the goal and
    its technologies cost}: those that could pay for themselves by a faster machine, a module, a beacon,
    faster labs, richer drills, or cheaper defence. The cheap ones start in the plan; the search tries the rest."""
    from scripts.ways import Prices, have
    f, (item, tech) = facts(), need
    price = Prices(have())
    raw = lambda t: units(f, t) * sum(n * price(p) for p, n in packs(f, t).items()) + (
        (lambda x: x[1] * price(x[0]) if x else 0.0)(trigger_item(f, t)))
    must = frozenset().union(*(item[x] for x in goal), *(tech[x] for x in learn)) - state.technologies
    whole = sum(n * price(x) for x, n in goal.items()) + sum(map(raw, must)) + 1.0
    w = World(goal, learn, state=state, allow=allow, without=without, need=need, nests=nests)
    cats = set().union(*(r.cats for r in w.recipes.values()))
    rows, out = f.kind_rows(), {}
    makes = {x for r in w.recipes.values() for x in r.gives}
    for t, all_of in tech.items():
        if t in must or t in state.technologies or t in without:
            continue
        opens, e = f.techs[t].unlocks, f.techs[t].effects
        kinds = [k for k in rows.values() if k.item in opens]
        runs = [x for x in w.kinds.values() if x.cats and not x.fed and x.item in makes]    # not the few in store
        better = [k for k in kinds if k.cats & cats and not any(
            x.cats & k.cats and x.speed >= k.speed for x in runs)]      # faster than all for it, or the first
        useful = ("machines" in allow and (better or "fast-inserter" in opens)) \
            or ("research" in allow and any(k in e for k in (
                "laboratory-speed", "mining-drill-productivity-bonus", "character-mining-speed"))) \
            or ("robots" in allow and flies(f, t)) \
            or (w.attacks and (t in _enemy.enemies()["research"] or guards(f, t))) \
            or ("modules" in allow and any(m in f.f["modules"] and w._useful(m) for m in opens)) \
            or ("beacons" in allow and "modules" in allow and any(
                f.f["entities"].get(n, {}).get("type") == "beacon" for n in opens))
        if useful:
            out[t] = sum(map(raw, all_of - must - state.technologies)) / whole
    return out


# -- the plan ------------------------------------------------------------------------------------------------

def plan(goal, state: State | None = None, *, place=None, trip=None, allow=ALLOW, without=(), extras=None,
         carry=True, nests=None, well=200.0, seconds=100.0, search=0.0, seed=1,
         say=None) -> Timetable:
    """The timetable that meets ``goal`` (``"rocket-part=100"``, a technology's name, or {item: how
    many}) soonest from ``state`` (default a bare character).

    ``place``: seconds of the player's time for each thing put down by hand (default 0.5; 0 for a run where
    putting down costs nothing). ``trip``: tiles from the stock to where robots build (default: grows with the
    base, from 30). ``allow``: what the plan may use beyond what the goal needs: ``modules``, ``beacons``,
    ``machines`` (better ones), ``research`` (faster labs, richer drills), ``robots`` (that build). ``without``: names of items,
    recipes, machines or technologies to do without. ``extras``: technologies to learn on top, in the
    place of the cheap ones chosen by themselves. ``carry``:
    belts have to be there for what is carried across the factory. ``nests``: pollution brings biters, and the plan pays
    for the mines and rounds that stop them: ``far`` (some 300 tiles, as on the kickoff's map), ``near`` (some 200, as on most),
    ``none``, or the pollution a minute that the ground before them takes up when half of the rest reaches them; default what the state says, ``near`` where it says nothing. ``well``: the
    yield of an oil well in percent. ``seconds``: the most the first plan may take; ``search``: seconds
    more for a better order. ``say(line)`` hears how it goes."""
    try:
        import highspy, numpy, scipy                            # noqa: F401, E401
    except ImportError:
        raise Misuse(NO_SOLVER) from None
    from . import find
    t0 = time.time()
    items, learn = (dict(goal), ()) if isinstance(goal, dict) else goal_of(goal)
    state = state or bare()
    place = (state.place if state.place is not None else PLACE) if place is None else float(place)
    trip = float(trip) if trip else None
    allow = tuple(allow)
    for x in allow:
        if x not in ALLOW:
            raise Misuse(f"allow takes {', '.join(ALLOW)}; got {x}")
    learn = tuple(x for x in learn if x not in state.technologies)
    if not learn and all(state.stock.get(x, 0) >= n for x, n in items.items()):
        raise Misuse("the goal is met already")
    f = facts()
    for x in without:
        if x not in f.recipes and x not in f.techs and x not in f.f["entities"] and x not in f.f["modules"]:
            raise Misuse(f"without {x}: no recipe, machine, module or technology of that name")
    need = needed(f, state.technologies, frozenset(without), state.stock)
    nests = _enemy.nests_of(state.nests if nests is None else nests)
    World(items, learn, state=state, allow=allow, without=without, need=need, nests=nests)  # says what cannot be made
    share = helpers(need, state, allow, without, items, learn, nests)
    data, asked, better = find.find(items, learn, state, need=need, share=share, extras=extras, allow=allow,
                                    without=without, place=place, carry=carry, trip=trip, well=well, seconds=seconds,
                                    search=search, seed=seed, say=say, nests=nests,
                                    sound=lambda x: not audit(_short(x)))
    data = _short(data)
    broken = audit(data)
    if broken:
        raise Misuse("the plan found breaks a rule, so it is not shown: "
                     + "; ".join(f"{k} ({v:.2%})" for k, v in sorted(broken.items(), key=lambda x: -x[1])))
    return Timetable(data, time.time() - t0, asked, better)

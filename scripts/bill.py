"""Bills, raw cost and capital value at design time (the prototype's ``material``, ``buildstock``,
``cost.item_cost`` and the design-time part of ``capital``). Uses only ``fk.api`` (B18).

- **Bill**: what must be in hand to build a layout (or several): each entity -> the item that
  places it (the catalog's ``placed_by``), counted, with the modules a layout carries in its
  entities' ``items`` (each module with its machine). ``added(before, after)`` is what a stage
  adds: the bill of the entities of ``after`` that do not stand in ``before`` (matched by name,
  cell and direction, whatever their keys).
- **Raw cost**: the bill expanded through recipes down to raw resources, by the toolkit's own
  rate planner (``ratio``): one expansion, so an item's recipe is the one ``ratio`` chooses (the
  recipe named like the item, then the oil recipes it prefers, else the first that makes it,
  with a ``several-recipes`` finding naming the others; ``recipes=`` names one). A recipe with
  several products is ``ratio``'s: the item is planned with it and the other products come out
  as ``also`` (they are not credited against the cost). ``stock=`` names intermediates the
  player has (``ratio``'s ``raw=``): the expansion stops at them. The intermediate totals are
  ``ratio``'s rows.
- **Capital value (raw units)**: the prototype's rule as it is: every raw resource is 1 raw
  unit (an ore, coal, stone, wood), a fluid 0 ("a pump moves 1200/s of water, so a fluid is
  nearly free"): so an iron plate is 1, a gear 2. ``item_value`` is the raw cost of one item in
  those units. Furnaces are planned electric (``machines={"smelting": "electric-furnace"}``) so
  no fuel is priced into a plate, as the prototype priced none. ``ratio`` counts the planned
  machines' productivity where a machine has it by itself (foundry, EM plant): the prototype did
  not; the difference is ``ratio``'s choice of machine, which ``machines=`` overrides.
- **Buckets** (the prototype's ``capital`` classes, design-time part): *productive* (assembling
  machines, furnaces, drills, labs, rocket silos, beacons, and the modules in them), *robots*,
  and *infrastructure* (belts, inserters, poles, pipes, chests, roboports, power...: the
  prototype counted it on neither side of its headline and only reported it). So a stage reads
  "N raw units, of which P productive capital and I infrastructure".
- **Capital per unit of output**: a design's productive capital over what its ends take per
  second (``rate_plan``), and the payback: that capital over the output valued in raw units per
  second (as the plays judged "payback in its own output").
- **Technology**: ``tech_value`` prices the packs a technology takes the same way;
  ``tech_total`` sums a technology and every prerequisite not yet researched.

    from scripts.bill import bill_of, added, raw_cost, as_filters, item_value
    b = raw_cost(bill_of(layout))
    print("\\n".join(b.table()))
    bill = as_filters(bill_of(layout))     # the library Bill module's `bill=` (stock.fk)
"""
from __future__ import annotations

import dataclasses
import json
import math
import os
import sys
from collections import Counter

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fk.api import Catalog, Misuse, rate_plan, ratio, tech_cost, technologies

from scripts._common import placed

#: the prototype's production entity types (capital.MAKERS): their capital is productive
PRODUCTIVE = ("assembling-machine", "furnace", "rocket-silo", "mining-drill", "lab", "beacon")
ROBOTS = ("construction-robot", "logistic-robot")
#: furnaces planned electric: a plate's value holds no fuel (the prototype priced none)
NO_FUEL = {"smelting": "electric-furnace"}
#: the prototype's weight of a technology whose effects are all military
MILITARY_WEIGHT = 0.25

_CAT = []


def catalog():
    if not _CAT:
        _CAT.append(Catalog.load())
    return _CAT[0]


# -- the data shape ----------------------------------------------------------------------------

@dataclasses.dataclass(frozen=True)
class Line:
    """One item of a bill: how many, its bucket, and its value in raw units (each and all)."""
    item: str
    count: float
    bucket: str = ""
    each: float | None = None              # raw units for one, once priced

    @property
    def value(self) -> float | None:
        return None if self.each is None else self.each * self.count


@dataclasses.dataclass(frozen=True)
class Bill:
    """A bill, its raw cost and its capital value: one shape for a layout's bill, a stage's
    added bill, and a literal bill. ``raw``/``middle`` are filled by ``raw_cost``."""
    title: str
    lines: tuple = ()                      # (Line, ...), by item
    raw: dict = dataclasses.field(default_factory=dict)       # {raw resource: amount}
    middle: dict = dataclasses.field(default_factory=dict)    # {intermediate: amount made}
    stock: tuple = ()                      # the intermediates the expansion stopped at
    notes: tuple = ()

    @property
    def counts(self) -> dict:
        return {l.item: l.count for l in self.lines}

    @property
    def value(self) -> float | None:
        if any(l.each is None for l in self.lines):
            return None
        return sum(l.value for l in self.lines)

    def buckets(self) -> dict:
        """{bucket: raw units}: productive, robots, infrastructure, other."""
        out = Counter()
        for l in self.lines:
            if l.value is not None:
                out[l.bucket or "other"] += l.value
        return dict(out)

    def headline(self) -> str:
        v, b = self.value, self.buckets()
        if v is None:
            return f"{self.title}: {sum(l.count for l in self.lines):g} items (not priced)"
        return (f"{self.title}: {v:,.0f} raw units, of which {b.get('productive', 0):,.0f} "
                f"productive capital, {b.get('infrastructure', 0):,.0f} infrastructure"
                + (f", {b['robots']:,.0f} robots" if b.get("robots") else "")
                + (f", {b['other']:,.0f} other" if b.get("other") else ""))

    def table(self) -> list:
        """The bill as text lines: item, count, bucket, raw units each and in all; then the raw
        resources and the intermediates."""
        out = [self.headline(), f"  {'item':32} {'count':>8} {'bucket':15} {'each':>9} {'value':>10}"]
        for l in self.lines:
            each = "-" if l.each is None else f"{l.each:,.2f}"
            val = "-" if l.value is None else f"{l.value:,.1f}"
            out.append(f"  {l.item:32} {l.count:>8g} {l.bucket:15} {each:>9} {val:>10}")
        if self.raw:
            out.append("  raw: " + ", ".join(f"{k} {v:,.1f}" for k, v in sorted(self.raw.items())))
        if self.middle:
            out.append("  made on the way: " + ", ".join(
                f"{k} {v:,.1f}" for k, v in sorted(self.middle.items())))
        if self.stock:
            out.append("  taken from stock (not expanded): " + ", ".join(self.stock))
        out.extend("  note: " + n for n in self.notes)
        return out


# -- the bill of a layout ------------------------------------------------------------------------

def item_of(name: str) -> str:
    """The item that places entity ``name``: the catalog's first ``placed_by``, else the name."""
    cat = catalog()
    if cat.has_entity(name):
        pb = cat.entity(name).get("placed_by") or ()
        if pb:
            return pb[0]
    return name


def bucket_of(name: str) -> str:
    """The prototype's capital bucket of entity ``name``."""
    cat = catalog()
    kind = cat.entity(name).get("type") if cat.has_entity(name) else ""
    if kind in PRODUCTIVE:
        return "productive"
    if kind in ROBOTS:
        return "robots"
    return "infrastructure"


def inserted(entity) -> Counter:
    """{item: count} an entity carries in its ``items`` attribute (the blueprint's item
    requests: modules, mostly): one for each inventory slot named."""
    out = Counter()
    raw = entity.attr("items")
    if not raw:
        return out
    try:
        rows = json.loads(raw)
    except (TypeError, ValueError):
        return out
    for r in rows:
        name = (r.get("id") or {}).get("name")
        n = len((r.get("items") or {}).get("in_inventory") or ()) or 1
        if name:
            out[name] += n
    return out


def _lines(counts: Counter, buckets: dict) -> tuple:
    return tuple(Line(i, c, buckets.get(i, "")) for i, c in sorted(counts.items()) if c)


def bill_of(*layouts, title=None) -> Bill:
    """What must be in hand to build ``layouts``: each entity's placing item and the items its
    ``items`` attribute inserts (modules), each in its machine's bucket."""
    # TEST: B12 the bill of a corpus layout counts one placing item for each entity and the
    #       modules its beacons and machines carry
    counts, buckets = Counter(), {}
    for lay in layouts:
        for e in lay.entities.values():
            it, b = item_of(e.name), bucket_of(e.name)
            counts[it] += 1
            buckets.setdefault(it, b)
            for m, n in inserted(e).items():
                counts[m] += n
                if b == "productive" or m not in buckets:
                    buckets[m] = b                  # a module counts with its machine
    names = [getattr(l, "name", "") or "layout" for l in layouts]
    return Bill(title or "bill of " + ", ".join(names), _lines(counts, buckets))


def bill_from(counts: dict, title="bill") -> Bill:
    """A literal bill: {item: count}. Buckets from the entity each item places, if any."""
    cat = catalog()

    def b(item):
        return bucket_of(item) if cat.has_entity(item) else ""
    return Bill(title, tuple(Line(i, c, b(i)) for i, c in sorted(counts.items()) if c))


def added(before, after, *, title=None) -> Bill:
    """What a stage adds: the bill of the entities of ``after`` that do not stand in
    ``before`` (by name, cell and direction). Entities of ``before`` gone from ``after`` are
    named in the notes ("taken up": they go back to the player)."""
    # TEST: B12 added(L, L) is empty; added(L, L + one chest) is one chest
    a, b = placed(before), placed(after)
    new, gone = b - a, a - b
    keep = Counter()
    for (name, x, y, d), n in new.items():
        keep[(name, x, y, d)] += n
    counts, buckets = Counter(), {}
    by_place = {}
    for e in after.entities.values():
        x, y = e.piece.xy(after.node)
        d = e.piece.dir(after.node)
        by_place.setdefault((e.name, x, y, None if d is None else int(getattr(d, "d", d))),
                            []).append(e)
    for k, n in keep.items():
        for e in by_place.get(k, [])[:n]:
            it, bk = item_of(e.name), bucket_of(e.name)
            counts[it] += 1
            buckets.setdefault(it, bk)
            for m, c in inserted(e).items():
                counts[m] += c
                buckets.setdefault(m, bk)
    taken = Counter()
    for (name, *_r), n in gone.items():
        taken[item_of(name)] += n
    notes = ("taken up: " + ", ".join(f"{k} {v}" for k, v in sorted(taken.items())),) if taken \
        else ()
    return Bill(title or f"added by {getattr(after, 'name', '') or 'after'} over "
                f"{getattr(before, 'name', '') or 'before'}", _lines(counts, buckets),
                notes=notes)


# -- raw cost and value --------------------------------------------------------------------------

_VALUES: dict = {}


def _expand(item, count, *, stock=(), machines=None, recipes=None):
    """``ratio`` of ``count`` ``item`` (its rates read as amounts: the expansion is linear):
    (raw {name: amount}, rows {item: amount made}, findings). An item ``ratio`` does not know
    (no recipe makes it, nothing mines it) is its own raw resource."""
    try:
        r = ratio(item, float(count), raw=tuple(stock), recipes=recipes,
                  machines={**NO_FUEL, **(machines or {})})
    except Misuse:
        return {item: float(count)}, {}, ()
    rows = {}
    for row in r.rows:
        if row.recipe and row.item != item:
            rows[row.item] = rows.get(row.item, 0.0) + row.rate
    return dict(r.raw), rows, tuple(r.findings)


def raw_weight(name: str) -> float:
    """The prototype's price of one unit of a raw resource: 1, a fluid 0."""
    return 0.0 if catalog().is_fluid(name) else 1.0


def item_value(item: str, *, stock=(), machines=None, recipes=None) -> float:
    """One ``item``'s value in raw units: its raw cost from the same expansion, each raw
    resource weighted by ``raw_weight``. An item in ``stock`` is priced at its own value all
    the same (stock is what is in hand, not free)."""
    key = (item, tuple(sorted(machines.items())) if machines else (),
           tuple(sorted(recipes.items())) if recipes else ())
    if key not in _VALUES:
        raw, _rows, _f = _expand(item, 1.0, machines=machines, recipes=recipes)
        _VALUES[key] = sum(a * raw_weight(n) for n, a in raw.items())
    return _VALUES[key]


def raw_cost(bill: Bill, *, stock=(), machines=None, recipes=None) -> Bill:
    """``bill`` expanded down to raw resources (stopping at ``stock``), its intermediate totals,
    and each line priced in raw units (``item_value``)."""
    # TEST: B12 the raw cost of one assembling-machine-2 is ratio's raw for it; its value in raw
    #       units is the prototype's 54 give or take ratio's recipe choice
    raw, middle, found = Counter(), Counter(), []
    for l in bill.lines:
        if l.item in stock:
            continue
        r, rows, f = _expand(l.item, l.count, stock=stock, machines=machines, recipes=recipes)
        raw.update(r)
        middle.update(rows)
        found.extend(f)
    lines = tuple(dataclasses.replace(l, each=item_value(l.item, machines=machines,
                                                         recipes=recipes)) for l in bill.lines)
    notes = bill.notes + tuple(sorted({f"{f.where}: {f.msg}" for f in found
                                       if f.code == "several-recipes"}))
    return dataclasses.replace(bill, lines=lines, raw=dict(raw), middle=dict(middle),
                               stock=tuple(s for s in stock if s in bill.counts or s in middle),
                               notes=notes)


def as_filters(bill: Bill, quality="normal") -> list:
    """The bill in the game's filter form, the library ``Bill`` module's ``bill=`` parameter
    (``fk/library/stock.fk``): one filter per item, counts rounded up, at most 1000."""
    # TEST: Y20 as_filters of a bill elaborates as Bill's bill= and lands whole in the filters
    rows = [l for l in bill.lines if l.count > 0 and not catalog().is_fluid(l.item)]
    if len(rows) > 1000:
        raise Misuse(f"as_filters: {len(rows)} items; one section holds 1000")
    return [{"index": k, "type": "item", "name": l.item, "quality": quality,
             "comparator": "=", "count": int(math.ceil(l.count))}
            for k, l in enumerate(rows, start=1)]


# -- capital per unit of output -----------------------------------------------------------------

@dataclasses.dataclass(frozen=True)
class Payback:
    productive: float                      # raw units
    output: dict                           # {item: items/s} the design's ends take
    output_value: float                    # raw units/s
    per_output: dict                       # {item: raw units of productive capital per item/s}
    payback_s: float | None                # productive / output_value

    def lines(self) -> list:
        out = [f"productive capital {self.productive:,.0f} raw units; output "
               + ", ".join(f"{i} {r:.3f}/s" for i, r in sorted(self.output.items()))
               + f" = {self.output_value:,.2f} raw units/s"]
        for i, v in sorted(self.per_output.items()):
            out.append(f"  build cost per unit of output: {v:,.0f} raw units per {i}/s")
        if self.payback_s is not None:
            out.append(f"  payback in its own output: {self.payback_s:,.0f} s "
                       f"({self.payback_s / 60:,.1f} min)")
        return out


def payback(design, layout=None, *, table=None, priced: Bill | None = None) -> Payback:
    """A design's productive capital over what it makes: the ends' planned rates
    (``rate_plan``: rows of kind ``end``, consumers), valued in raw units. ``priced``: the
    priced bill of the layout (default ``raw_cost(bill_of(layout or design.layout))``)."""
    # TEST: K24 payback of a corpus design uses rate_plan's end rates and the productive bucket
    lay = layout if layout is not None else design.layout
    b = priced or raw_cost(bill_of(lay))
    prod = b.buckets().get("productive", 0.0)
    rp = rate_plan(design, table, layout=lay)
    out = Counter()
    for r in rp.rows:
        if r.kind == "end" and r.role == "consumer":
            for it in r.items:
                out[it] += r.planned / max(1, len(r.items))
    val = sum(r * item_value(i) for i, r in out.items())
    per = {i: prod / r for i, r in out.items() if r > 0}
    return Payback(prod, dict(out), val, per, prod / val if val > 0 else None)


# -- technology ---------------------------------------------------------------------------------

def tech_value(name, level=None) -> float:
    """The packs technology ``name`` takes (one level), priced in raw units, times the
    prototype's weight (0.25 for one whose effects are all military). A trigger technology is
    0 (it takes no packs)."""
    c = tech_cost(name, level)
    if c.by_trigger:
        return 0.0
    t = technologies().get(name)
    eff = set((t.effects or {}).keys()) if t else set()
    mil = {"ammo-damage", "gun-speed", "turret-attack", "artillery-range"}
    w = MILITARY_WEIGHT if eff and eff <= mil else 1.0
    return w * sum(a * item_value(p) for p, a in c.total().items())


@dataclasses.dataclass(frozen=True)
class TechTotal:
    target: str
    techs: tuple                            # every technology to research, prerequisites first
    packs: dict                             # {pack: amount}
    seconds: float                          # lab-seconds: sum of count x time (one lab)
    triggers: tuple                         # (tech, trigger) of trigger technologies
    value: float                            # raw units

    def lines(self) -> list:
        return [f"{self.target}: {len(self.techs)} technologies to research, "
                f"{self.value:,.0f} raw units, {self.seconds:,.0f} lab-seconds",
                "  packs: " + ", ".join(f"{p} {a:,.0f}" for p, a in sorted(self.packs.items())),
                *(f"  trigger {t}: {tr}" for t, tr in self.triggers)]


def tech_total(name, researched=()) -> TechTotal:
    """Technology ``name`` and every prerequisite not in ``researched``, summed (the owner: a
    total over prerequisites is the script's own sum)."""
    # TEST: F2 tech_total of a technology with researched prerequisites sums only the others
    techs = technologies()
    if name not in techs:
        raise Misuse(f"no technology {name!r}")
    done, order = set(researched), []

    def visit(t):
        if t in done or t in order:
            return
        for p in techs[t].prerequisites:
            visit(p)
        order.append(t)
    visit(name)
    packs, secs, trig, val = Counter(), 0.0, [], 0.0
    for t in order:
        c = tech_cost(t)
        if c.by_trigger:
            trig.append((t, c.trigger))
            continue
        packs.update(c.total())
        secs += (c.count or 0) * (c.time or 0)
        val += tech_value(t)
    return TechTotal(name, tuple(order), dict(packs), secs, tuple(trig), val)


# -- what a play's record holds of capital -------------------------------------------------------

def standing_capital(record) -> list:
    """For each interval of a play's record (K19, ``read_record``): the raw-unit value of what
    stands by bucket, of the robots (busy, idle), of the research done, and the doubling time
    of the productive part over the record. Not the prototype's ``score``: the record has no
    machine's share of the time it ran and no items held anywhere (its stock), so "working" and
    "idle" cannot be told apart here (see the gaps in README). -> [dict], one per interval."""
    # TEST: K19 standing_capital of a record with stands rows values each by its placing item
    rows = []
    for iv in record.intervals:
        b = Counter()
        for name, n in (iv.stands or {}).items():
            b[bucket_of(name)] += n * item_value(item_of(name))
        busy, idle = iv.robots or (0, 0)
        robot = item_value("construction-robot")
        done = iv.research[2] if len(iv.research or ()) > 2 else ()
        rows.append({"tick": iv.tick, "productive": b.get("productive", 0.0),
                     "infrastructure": b.get("infrastructure", 0.0),
                     "robots_busy": busy * robot, "robots_idle": idle * robot,
                     "research": sum(tech_value(t) for t in done)})
    if len(rows) >= 2 and rows[0]["productive"] > 0 and rows[-1]["productive"] > rows[0]["productive"]:
        span = (rows[-1]["tick"] - rows[0]["tick"]) / 60.0
        g = math.log(rows[-1]["productive"] / rows[0]["productive"])
        rows[-1]["doubling_s"] = span * math.log(2) / g if g > 0 else None
    return rows


# -- the example ---------------------------------------------------------------------------------

def _story_stages(tmp):
    """The story's stage layouts, copied first (another worker rebuilds them)."""
    import glob
    import re
    import shutil
    from fk.api import read_layout
    from scripts._common import ROOT
    got = []
    for p in sorted(glob.glob(os.path.join(ROOT, "story", "out", "i*.fkp"))):
        m = re.fullmatch(r"i(\d+)\.fkp", os.path.basename(p))
        if m:
            dst = os.path.join(tmp, os.path.basename(p))
            shutil.copyfile(p, dst)
            got.append((int(m.group(1)), dst))
    return [(k, read_layout(p)) for k, p in sorted(got)]


def _example():
    import tempfile
    import shutil
    from fk.api import elaborate, force, read_layout
    from scripts._common import CORPUS, corpus
    force("all")
    print("one item each:", ", ".join(f"{i} {item_value(i):g}" for i in
                                      ("iron-plate", "iron-gear-wheel", "electronic-circuit",
                                       "assembling-machine-2", "plastic-bar")))
    d = elaborate(corpus("chain-redchain"))
    lay = read_layout(os.path.join(CORPUS, "chain-redchain", "layout.fkp"), d)
    b = raw_cost(bill_of(lay, title="chain-redchain"))
    for ln in b.table():
        print(ln)
    s = raw_cost(bill_of(lay, title="chain-redchain, plates from stock"),
                 stock=("iron-plate", "copper-plate", "steel-plate"))
    print("with plates from stock:", ", ".join(f"{k} {v:,.1f}" for k, v in sorted(s.raw.items())))
    for ln in payback(d, lay, priced=b).lines():
        print(ln)
    print("as_filters (first 3):", as_filters(b)[:3])
    for ln in tech_total("automation-2").lines():
        print(ln)
    tmp = tempfile.mkdtemp(prefix="fk-bill-")
    try:
        stages = _story_stages(tmp)
        prev = None
        for k, lay_k in stages:
            if prev is None:
                print(raw_cost(bill_of(lay_k, title=f"story i{k}")).headline())
            else:
                print(raw_cost(added(prev, lay_k, title=f"story i{k} adds")).headline())
            prev = lay_k
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    _example()

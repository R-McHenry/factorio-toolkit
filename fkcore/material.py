"""fkcore.material: what a bill costs in materials, and where the material goes (4.0.16).

Rory, 2026-11-16: "both builds pre routing and pastes should talk about stock", and "we need to
have talk about the material cost of that stock ... So stuff like 40% of the iron goes towards
belts should be good talk". The play of 2026-11-15/16 pasted 618 belts against about 700 in
stock, 11 provider chests with 10 in the kit and 26 fast inserters with 20, and each was found
only when a replay died, because nothing said the counts unless asked.

So every bill the toolkit handles can be said in three ways, all informative and never a gate:

- **by item, against stock**: ``need/have`` per item and what is short (``bill_text``,
  ``short_text``). The stock is the logistic networks' contents (what robots build from), read
  live (``read_network``, one small RCON reply) and kept as ``out/stock.json``; a build with no
  game link reads that file (or ``out/avail.json``'s per-entity counts) and says how old it is
  (``last_stock``), or says "stock unread";
- **in materials**: each item taken down its recipes to the materials a base makes in bulk
  (``BASIC``: iron, copper and steel plates, plastic, stone, coal, wood, sulfur; a fluid is free,
  anything with no recipe counts as itself), the recipe of the item's own name first, else the
  first non-recycling recipe that makes it (``raw``);
- **where it goes**: the shares of each material by what holds it, grouped by the kind of
  entity an item places (belts, inserters, poles, assemblers, chests ...; an item that places
  nothing is its own group), in plain sentences (``share_text``): "this layout is 14,200 iron
  plates: 41% in belts, 22% in inserters ...". For production statistics, ``made_text`` says what
  share of the plates made sits in each group's products ("of the 24,000 iron plates made by
  1h00m, 38% went into belts").

``python -m fkcore material`` (``fk material``) prints them for a layout, two layouts' difference,
a bill, the network's stock or what was made. Pure apart from ``read_network`` / ``read_made``
(the game link) and the stock file.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field

__all__ = ["BASIC", "raw", "item_of", "group_of", "Breakdown", "breakdown", "bill_of",
           "layout_bill", "added_bill", "share_text", "stock_share_text", "made_text",
           "bill_text", "short_text", "lua_network", "read_network", "save_stock", "last_stock",
           "Stock", "num", "age_text", "paste_lines", "STOCK_FILE"]

#: the materials a bill is said in: what a base makes in bulk (a plate, a bar, a raw solid)
BASIC = ("iron-plate", "copper-plate", "steel-plate", "plastic-bar", "stone", "coal", "wood",
         "sulfur")
#: how a material is named in a sentence (singular, plural)
NAMES = {"iron-plate": ("iron plate", "iron plates"), "copper-plate": ("copper plate",
         "copper plates"), "steel-plate": ("steel plate", "steel plates"),
         "plastic-bar": ("plastic bar", "plastic bars"), "stone": ("stone", "stone"),
         "coal": ("coal", "coal"), "wood": ("wood", "wood"), "sulfur": ("sulfur", "sulfur")}
#: an entity type -> the group its item is counted in
GROUPS = {"transport-belt": "belts", "underground-belt": "belts", "splitter": "belts",
          "loader": "belts", "loader-1x1": "belts", "lane-splitter": "belts",
          "inserter": "inserters", "electric-pole": "poles", "pipe": "pipes",
          "pipe-to-ground": "pipes", "pump": "pipes", "offshore-pump": "pipes",
          "storage-tank": "pipes", "assembling-machine": "assemblers", "furnace": "furnaces",
          "mining-drill": "drills", "container": "chests", "logistic-container": "chests",
          "roboport": "roboports", "lab": "labs", "beacon": "beacons", "boiler": "power",
          "generator": "power", "solar-panel": "power", "accumulator": "power",
          "reactor": "power", "heat-pipe": "power", "steam-turbine": "power",
          "straight-rail": "rails", "curved-rail-a": "rails", "curved-rail-b": "rails",
          "half-diagonal-rail": "rails", "legacy-straight-rail": "rails",
          "legacy-curved-rail": "rails", "rail-signal": "rails", "rail-chain-signal": "rails",
          "train-stop": "rails", "locomotive": "trains", "cargo-wagon": "trains",
          "fluid-wagon": "trains", "rocket-silo": "silo", "wall": "walls", "gate": "walls",
          "ammo-turret": "turrets", "electric-turret": "turrets", "fluid-turret": "turrets",
          "artillery-turret": "turrets", "radar": "radars", "lamp": "circuits",
          "constant-combinator": "circuits", "arithmetic-combinator": "circuits",
          "decider-combinator": "circuits", "selector-combinator": "circuits",
          "power-switch": "circuits", "construction-robot": "robots",
          "logistic-robot": "robots"}
#: the shares a sentence names before "the rest"
TOP = 4
#: the short items a line names one by one
SHORT_SHOWN = 12
#: the stock file a live read writes and a linkless build reads
STOCK_FILE = "stock.json"


def num(v):
    """A count as a sentence says it: 14,200; 2.5; 0."""
    f = float(v or 0)
    if abs(f) >= 100 or f.is_integer():
        return f"{round(f):,}"     # scan: an amount
    return f"{f:.1f}"


def _plural(mat, n):
    one, many = NAMES.get(mat, (mat, mat))
    return one if round(float(n)) == 1 else many     # scan: a count


# -- items and their recipes ----------------------------------------------------------------------
def _entities(cat):
    return getattr(cat, "_entities", {}) or {}


def item_of(cat, entity):
    """The item that places ``entity`` (a rail's is ``rail``), else the entity's own name."""
    try:
        row = cat.entity(entity)
    except KeyError:
        return entity
    placed = row.get("placed_by") or ()
    return placed[0] if placed else entity


def _placer_index(cat):
    idx = getattr(cat, "_fk_material_placer", None)
    if idx is None:
        idx = {}
        for name, row in _entities(cat).items():
            for it in (row.get("placed_by") or (name,)):
                idx.setdefault(it, row.get("type", ""))
        try:
            cat._fk_material_placer = idx
        except AttributeError:
            pass
    return idx


def group_of(cat, item):
    """The group ``item`` is counted in: the kind of entity it places (belts, inserters, ...), or
    the item itself when it places nothing (iron-gear-wheel, electronic-circuit)."""
    kind = _placer_index(cat).get(item)
    if kind is None:
        return item
    return GROUPS.get(kind, kind)


_MINED = None


def _mined():
    """The items a resource gives (an ore is mined, whatever else makes it: 2.0's asteroid
    crushing makes iron ore too)."""
    global _MINED
    if _MINED is None:
        try:
            from . import facts
            _MINED = frozenset(it for r in facts.load()["resources"].values()
                               for it in (r.get("results") or ()))
        except (OSError, KeyError, ValueError, TypeError):
            _MINED = frozenset()
    return _MINED


def _recipe_for(cat, item):
    if cat.has_recipe(item):
        r = cat.recipe(item)
        if any(p.get("name") == item for p in r.get("products", ())):
            return r
    for r in cat.recipes():
        if r.get("category") == "recycling":
            continue
        if any(p.get("name") == item for p in r.get("products", ())):
            return r
    return None


def _made(r, item):
    from .catalog import expected
    n = sum(expected(p) if "amount" in p or "amount_min" in p else p.get("probability", 1)
            for p in r.get("products", ()) if p.get("name") == item)
    return n or 1


def raw(cat, item, memo=None, open_=None):
    """{material: amount} one ``item`` takes, down its recipes to ``BASIC``. A fluid takes
    nothing; an item with no recipe (an ore, a modded raw) counts as itself."""
    memo = {} if memo is None else memo
    open_ = set() if open_ is None else open_
    if item in memo:
        return memo[item]
    if item in BASIC or item in _mined():
        memo[item] = {item: 1.0}
        return memo[item]
    try:
        if cat.is_fluid(item):
            memo[item] = {}
            return memo[item]
    except (KeyError, AttributeError):
        pass
    r = _recipe_for(cat, item)
    if r is None or item in open_:
        memo[item] = {item: 1.0}
        return memo[item]
    made = _made(r, item)
    open_.add(item)
    out = {}
    for ing in r.get("ingredients", ()):
        if ing.get("type") == "fluid":
            continue
        for mat, n in raw(cat, ing["name"], memo, open_).items():
            out[mat] = out.get(mat, 0.0) + n * float(ing.get("amount", 1)) / made
    open_.discard(item)
    memo[item] = out
    return out


# -- bills ----------------------------------------------------------------------------------------
def bill_of(cat, entities, dnp=False):
    """{item: count} of ``entities`` (fkp.Entity-like: ``name``, ``attrs``): the items that place
    them. ``dnp``: count the do-not-populate ones (never built) instead of the built ones."""
    out = {}
    for e in entities:
        if bool((getattr(e, "attrs", None) or {}).get("dnp")) != bool(dnp):
            continue
        it = item_of(cat, e.name)
        out[it] = out.get(it, 0) + 1
    return out


_DEFAULT_CAT = []


def _at(e, node=None, cat=None):
    """Where an entity stands, as two layouts of one factory compare it: its name and twice its
    centre (``cells.centre2`` of its origin cell, size and direction; a rail piece's record cell
    is its game position). ``node``: the entity's layout's (None: the entity's own, for a list
    of one layout's entities). ``cat``: None takes the default catalog."""
    from . import cells
    node = e.node if node is None else node
    cell, d = e.xy(node), e.d(node)
    if cat is None:
        if not _DEFAULT_CAT:
            from .catalog import Catalog
            _DEFAULT_CAT.append(Catalog.load())
        cat = _DEFAULT_CAT[0]
    try:
        if cat.is_rail(e.name):
            return (e.name, 2 * cell[0], 2 * cell[1])
        return (e.name,) + tuple(cells.centre2(cell, cat.size(e.name), d))
    except (KeyError, ValueError):      # a prototype the catalog lacks, or a direction between
        return (e.name, cell, d)        # the compass points: its cell and direction


def _ents(lay):
    """(entities, node): a layout's, or a list of one layout's entities (their own node)."""
    if lay is None:
        return [], None
    if hasattr(lay, "entities"):
        return list(lay.entities.values()), lay.node
    return list(lay), None


def added_bill(cat, new, old):
    """(added, dnp, kept): {item: count} of the entities of ``new`` that ``old`` has not at the
    same name and position (built ones, and the dnp ones apart), and how many stand in both.
    ``new``, ``old``: layouts, or each the entities of one layout."""
    new, new_node = _ents(new)
    old, old_node = _ents(old)
    have = {_at(e, old_node, cat) for e in old}
    fresh = [e for e in new if _at(e, new_node, cat) not in have]
    return bill_of(cat, fresh), bill_of(cat, fresh, dnp=True), len(new) - len(fresh)


def layout_bill(cat, path):
    """{item: count} of a .fkp file's built entities, and the dnp ones apart."""
    from . import fkp
    lay = fkp.load(path)
    ents = list(lay.entities.values())
    return bill_of(cat, ents), bill_of(cat, ents, dnp=True)


# -- breakdowns -----------------------------------------------------------------------------------
@dataclass
class Breakdown:
    totals: dict = field(default_factory=dict)      # material -> amount
    by: dict = field(default_factory=dict)          # material -> {group: amount}
    count: dict = field(default_factory=dict)       # group -> items

    def main(self):
        """The materials, largest first: the plates, bars and raw solids of ``BASIC``, then what
        has no recipe here (an ore an item takes as it is, uranium)."""
        return sorted(self.totals, key=lambda m: (m not in BASIC, -self.totals[m], m))


def breakdown(cat, bill, memo=None):
    """``bill`` {item: count} in materials, each material by group."""
    memo = {} if memo is None else memo
    bd = Breakdown()
    for item, n in bill.items():
        if not n:
            continue
        g = group_of(cat, item)
        bd.count[g] = bd.count.get(g, 0) + n
        for mat, per in raw(cat, item, memo).items():
            amt = per * n
            if amt <= 0:
                continue
            bd.totals[mat] = bd.totals.get(mat, 0.0) + amt
            row = bd.by.setdefault(mat, {})
            row[g] = row.get(g, 0.0) + amt
    return bd


def _shares(row, total, top=TOP, verb="in"):
    parts, rest = [], total
    for g, amt in sorted(row.items(), key=lambda kv: (-kv[1], kv[0]))[:top]:
        pct = round(100 * amt / total) if total else 0     # scan: a percentage
        if pct < 1:
            break
        parts.append(f"{pct}% {verb} {g}")
        rest -= amt
    if rest > 0.005 * total and parts:
        parts.append(f"{round(100 * rest / total)}% "     # scan: a percentage
                     + ("elsewhere (intermediates, science, stock, burnt)" if verb == "into"
                        else "the rest"))
    return parts


def share_text(bd, what="this layout", top=TOP, detail=2, verb="in", be="is"):
    """One sentence: "this layout is 14,200 iron plates: 41% in belts, 22% in inserters, 18% in
    assemblers, 19% the rest; 3,100 copper plates: ...; and 120 steel plates, 40 plastic bars".
    The ``detail`` largest materials get their shares, the others their totals."""
    mats = [m for m in bd.main() if bd.totals[m] >= 0.5]     # scan: an amount
    if not mats:
        return f"{what} takes no materials"
    said = []
    for m in mats[:detail]:
        parts = _shares(bd.by.get(m, {}), bd.totals[m], top, verb)
        said.append(f"{num(bd.totals[m])} {_plural(m, bd.totals[m])}"
                    + (f": {', '.join(parts)}" if parts else ""))
    tail = [f"{num(bd.totals[m])} {_plural(m, bd.totals[m])}" for m in mats[detail:]]
    text = f"{what} {be} " + "; ".join(said)
    if tail:
        text += "; and " + ", ".join(tail)
    return text


def stock_share_text(bd, what="the network holds", top=TOP, detail=2):
    """"the network holds 9,800 iron plates' worth: 40% of it as belts, 22% as iron-plate ..."."""
    mats = [m for m in bd.main() if bd.totals[m] >= 0.5]     # scan: an amount
    if not mats:
        return f"{what} nothing that takes materials"
    said = []
    for m in mats[:detail]:
        parts = _shares(bd.by.get(m, {}), bd.totals[m], top, "as")
        if parts:
            parts[0] = parts[0].replace("% as", "% of it as", 1)
        said.append(f"{num(bd.totals[m])} {_plural(m, bd.totals[m])}' worth"
                    + (f": {', '.join(parts)}" if parts else ""))
    tail = [f"{num(bd.totals[m])} {_plural(m, bd.totals[m])}" for m in mats[detail:]]
    return f"{what} " + "; ".join(said) + (("; and " + ", ".join(tail)) if tail else "")


def made_text(cat, made, when="", top=TOP, materials=("iron-plate", "copper-plate"), memo=None):
    """What share of each plate made sits in each group's products: ``made`` {item: made total}
    (production statistics). A product counts once, as made (its gears are inside it: a gear
    that went into a belt is the belt's); plates in intermediates, science, stock, or burnt are
    "the rest". -> lines."""
    memo = {} if memo is None else memo
    out = []
    for mat in materials:
        total = float(made.get(mat, 0) or 0)
        if total <= 0:
            continue
        row = {}
        for item, n in made.items():
            if not n or item == mat:
                continue
            g = group_of(cat, item)
            if g == item:                       # an intermediate: its plates are its product's
                continue
            per = raw(cat, item, memo).get(mat, 0.0)
            if per:
                row[g] = row.get(g, 0.0) + per * float(n)
        held = sum(row.values())
        parts = _shares(row, max(total, held), top, "into")
        if parts:
            parts[0] = parts[0].replace("% into", "% went into", 1)
        line = (f"of the {num(total)} {_plural(mat, total)} made{(' by ' + when) if when else ''}"
                + (f", {', '.join(parts)}" if parts else ", none went into anything placeable"))
        if held > total:
            # the products hold more plates than were made: their parts came from stock (a kit)
            line += (f" (counted against the {num(held)} {_plural(mat, held)} the products made "
                     "hold: more than was made, the rest of their parts came from stock)")
        out.append(line)
    return out


# -- stock ----------------------------------------------------------------------------------------
@dataclass
class Stock:
    items: dict = field(default_factory=dict)      # item -> count in the logistic networks
    tick: int | None = None
    networks: int = 0
    source: str = ""                               # "live", or the file it came from
    age: float | None = None                       # seconds since it was read (None: live)
    partial: bool = False                          # only some items were read (avail.json)

    def has(self, item):
        return item in self.items or not self.partial

    def get(self, item):
        return int(self.items.get(item, 0))

    def where(self):
        if self.source == "live":
            return f"the network now{f' (tick {self.tick})' if self.tick is not None else ''}"
        age = age_text(self.age) if self.age is not None else "of unknown age"
        return f"the last read, {age} ({self.source}{f', tick {self.tick}' if self.tick else ''})"


def age_text(seconds):
    s = max(0, int(seconds or 0))
    if s < 90:
        return f"{s} s old"
    if s < 5400:
        return f"{round(s / 60)} min old"     # scan: a time
    if s < 2 * 86400:
        return f"{s / 3600:.1f} h old"
    return f"{s / 86400:.0f} days old"


def lua_network(force, surface):
    """What the force's logistic networks on ``surface`` hold, item by item (what robots build
    from), with the tick: a small reply, nothing written."""
    q = json.dumps
    return f"""
local f, s = game.forces[{q(force)}], game.get_surface({q(surface)})
if not f or not s then rcon.print('{{"error":"no force or surface"}}') return end
local stock, nets = {{}}, 0
for _, ln in pairs(f.logistic_networks[s.name] or {{}}) do
  nets = nets + 1
  for _, it in pairs(ln.get_contents()) do stock[it.name] = (stock[it.name] or 0) + it.count end
end
rcon.print(helpers.table_to_json{{tick = game.tick, networks = nets, stock = stock}})
"""


def read_network(r, force, surface):
    """The live read (``lua_network``) -> Stock."""
    text = r.lua(lua_network(force, surface)).strip()
    try:
        raw_ = json.loads(text)
    except ValueError:
        raise OSError(f"stock read failed: {text[:200]}") from None
    if not isinstance(raw_, dict):
        raise OSError(f"stock read failed: {text[:200]}")
    if raw_.get("error"):
        raise OSError(f"stock read: {raw_['error']}")
    st = raw_.get("stock")
    items = {str(k): int(v) for k, v in (st.items() if isinstance(st, dict) else ())}
    return Stock(items, int(raw_.get("tick") or 0), int(raw_.get("networks") or 0), "live")


def lua_area_bill(force, surface, area):
    """What robots must bring to ``area`` now: its entity ghosts and the targets of what stands
    marked for upgrade, by the item that places them, and the networks' stock beside them."""
    q = json.dumps
    x0, y0, x1, y1 = (float(v) for v in area)
    return f"""
local f, s = game.forces[{q(force)}], game.get_surface({q(surface)})
if not f or not s then rcon.print('{{"error":"no force or surface"}}') return end
local box = {{{{{x0}, {y0}}}, {{{x1}, {y1}}}}}
local function item(p)
  local its = p and p.items_to_place_this
  local it = its and its[1]
  if not it then return nil end
  return type(it) == 'string' and it or it.name
end
local gh, up = {{}}, {{}}
for _, g in pairs(s.find_entities_filtered{{area = box, type = 'entity-ghost', force = f}}) do
  local n = item(g.ghost_prototype) or g.ghost_name
  gh[n] = (gh[n] or 0) + 1
end
pcall(function()
  for _, e in pairs(s.find_entities_filtered{{area = box, to_be_upgraded = true, force = f}}) do
    local t = e.get_upgrade_target()
    local n = t and (item(t) or t.name)
    if n then up[n] = (up[n] or 0) + 1 end
  end
end)
local stock, nets = {{}}, 0
for _, ln in pairs(f.logistic_networks[s.name] or {{}}) do
  nets = nets + 1
  for _, it in pairs(ln.get_contents()) do stock[it.name] = (stock[it.name] or 0) + it.count end
end
rcon.print(helpers.table_to_json{{tick = game.tick, networks = nets, stock = stock, ghosts = gh, upgrades = up}})
"""


def _counts(v):
    return {str(k): int(n) for k, n in (v.items() if isinstance(v, dict) else ())}


def read_area_bill(r, force, surface, area):
    """-> (bill {item: ghosts + upgrades waiting in ``area``}, Stock of the networks now)."""
    text = r.lua(lua_area_bill(force, surface, area)).strip()
    try:
        raw_ = json.loads(text)
    except ValueError:
        raise OSError(f"bill read failed: {text[:200]}") from None
    if not isinstance(raw_, dict):
        raise OSError(f"bill read failed: {text[:200]}")
    if raw_.get("error"):
        raise OSError(f"bill read: {raw_['error']}")
    bill = _counts(raw_.get("ghosts"))
    for it, n in _counts(raw_.get("upgrades")).items():
        bill[it] = bill.get(it, 0) + n
    return bill, Stock(_counts(raw_.get("stock")), int(raw_.get("tick") or 0),
                       int(raw_.get("networks") or 0), "live")


def save_stock(root, st, what=""):
    """Keep ``st`` as ``<root>/out/stock.json`` for a later build without a game link."""
    out = os.path.join(root, "out")
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, STOCK_FILE)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"tick": st.tick, "networks": st.networks, "read_at": time.time(),
                   "what": what, "stock": st.items}, fh, indent=0, sort_keys=True)
        fh.write("\n")
    return path


def last_stock(root, now=None):
    """The last saved read: ``out/stock.json``, else ``out/avail.json``'s per-entity counts (only
    the items it read), else None."""
    now = time.time() if now is None else now
    path = os.path.join(root, "out", STOCK_FILE)
    try:
        with open(path, encoding="utf-8") as fh:
            raw_ = json.load(fh)
        at = float(raw_.get("read_at") or os.path.getmtime(path))
        return Stock({str(k): int(v) for k, v in (raw_.get("stock") or {}).items()},
                     raw_.get("tick"), int(raw_.get("networks") or 0), f"out/{STOCK_FILE}",
                     now - at)
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    path = os.path.join(root, "out", "avail.json")
    try:
        with open(path, encoding="utf-8") as fh:
            raw_ = json.load(fh)
        rows = raw_.get("entities") or []
        rows = rows.values() if isinstance(rows, dict) else rows
        items = {str(row.get("item") or row.get("entity")): int(row.get("stock") or 0)
                 for row in rows if isinstance(row, dict)}
        return Stock(items, raw_.get("tick"), int(raw_.get("networks") or 0), "out/avail.json",
                     now - os.path.getmtime(path), partial=True)
    except (OSError, ValueError, TypeError, AttributeError):
        return None


# -- lines ----------------------------------------------------------------------------------------
def _short(bill, stock):
    if stock is None:
        return {}
    return {it: n - stock.get(it) for it, n in bill.items()
            if stock.has(it) and stock.get(it) < n}


def bill_text(bill, stock=None, most=16, label="bill"):
    """``bill[transport-belt=618/702 underground-belt=40/12(-28) ...]``: need/have per item, most
    first, every short item shown; ``?`` for an item the stock did not read."""
    order = sorted(bill, key=lambda it: (-bill[it], it))
    short = _short(bill, stock)
    shown = sorted(short, key=lambda it: (-short[it], it))[:most]
    shown += [it for it in order if it not in short][:max(0, most - len(shown))]
    shown = sorted(shown, key=lambda it: (-bill[it], it))

    def one(it):
        n = bill[it]
        if stock is None:
            return f"{it}={n}"
        if not stock.has(it):
            return f"{it}={n}/?"
        have = stock.get(it)
        return f"{it}={n}/{have}" + (f"({have - n:+d})" if have < n else "")
    more = len(order) - len(shown)
    return (f"{label}[{' '.join(one(it) for it in shown)}"
            + (f" +{more} kinds" if more else "") + "]")


def short_text(bill, stock):
    """``short[underground-belt=28 fast-inserter=6]: 34 stay ghosts until made or brought``, or
    the margin when nothing is short."""
    if stock is None:
        return ("stock unread: no live read and no out/stock.json (a paste, a build with the "
                "game link, or fk material --stock --live keeps one)")
    short = _short(bill, stock)
    if not short:
        read = [it for it in bill if stock.has(it)]
        if not read:
            return "stock: none of these items was read"
        low = min(read, key=lambda it: (stock.get(it) - bill[it], it))
        return (f"short[] the network covers all {len(read)} kinds read; the thinnest is {low} "
                f"({stock.get(low)} for {bill[low]}, {stock.get(low) - bill[low]:+d})")
    n = sum(short.values())
    rows = sorted(short.items(), key=lambda kv: (-kv[1], kv[0]))
    more = rows[SHORT_SHOWN:]
    return (f"short[{' '.join(f'{it}={k}' for it, k in rows[:SHORT_SHOWN])}"
            + (f" +{len(more)} kinds ({num(sum(k for _i, k in more))})" if more else "")
            + f"] {num(n)} stay ghosts until made or brought")


def paste_lines(cat, bill, stock, what="the paste", indent="  "):
    """Two compact lines for a paste: the bill against the stock and what is short, then the
    material sentence. ``bill`` {item: ghosts laid}."""
    if not bill:
        return [f"{indent}stock: {what} lays no ghosts (nothing for robots to bring)"]
    n = sum(bill.values())
    first = (f"{indent}{bill_text(bill, stock)} {num(n)} ghosts in {len(bill)} kinds"
             + (f" against {stock.where()}" if stock is not None else "")
             + f"; {short_text(bill, stock)}")
    bd = breakdown(cat, bill)
    return [first, f"{indent}material: {share_text(bd, what)}"]

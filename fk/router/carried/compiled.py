"""The compile store (3.1, PLAN-3.1 31-store): sealed modules compile once, into one store.

A sealed module is a compile unit: its own nets (those whose innermost sealed module it is) are
routed alone in its frame, so what they lay depends only on what stands in the frame. The router
(``route._route_layout``) keys each unit by that, and a unit whose key the store holds takes the
stored routes, moved to its frame, with nothing searched: a twin later in the build, a module
moved, the next build, the world build after a lab build.

Layout, under the game folder's ``out``::

    out/compiled/<module>/<key>.json     one entry per key, never rewritten
    out/compiled/<module>/current        the key the last build wrote or laid from

``<module>`` is the module's name (``Gears``); ``<key>`` is ``route.unit_key``'s sha (20 hex).
An entry is JSON: ``router`` (the ROUTER it was laid by), ``module``, ``key``, ``unit`` (the
instance it was first laid from), ``inputs`` (what the key covers, for the reader: see below) and
``nets``: {net name relative to the unit: [[tag, name, x, y, dir, attrs, own net], ...]}, the
carriers in the unit's unturned frame (its top-left is 0,0; a unit turned 180 degrees stores
unturned, ``route._UnitTurn``), a lane pair's inserter with its ``a+b`` own net.

The key (one rule, ``route.unit_key``) covers everything the unit's nets are laid to:

- ``router_key()``: ``ROUTER``, the router version a person raises, and the toolkit's code, so
  any change to the code lays every stored unit again once;
- the module's source and parameters, through what they elaborate to: the frame's size, the
  instances placed in it (kind, parameters, place, turn), every entity standing in the frame
  (machines, Literals, the children's routes, a route the player holds), and each net's ends,
  items and lanes;
- its children's keys (the sealed units inside it, keyed first);
- the catalog and terrain facts it was laid against: the catalog's version and the footprint of
  every entity name in the frame, the terrain tiles in the frame, the router's settings (the
  hand, the ribbon tiers, the pipe material);
- the player's route-file inputs (3.0's per-net files, ``fkcore.design``): a net held (``fk
  hold``, ``status: held``) stands in the frame and is in the key as what stands; a seed (``fk
  seed``) is in the key as the net's seed. Edit one and the key changes, and the build reads it.

Old stores are not read: the 2.1.31 router store (``out/compiled/<key>.json``, flat) and the
3.0 design store (``out/design/modules/<module>/<key>.fkp``) stay as reference, and a build
that finds either says so in one line (``old_lines``). Nothing is migrated.

``Store`` is what the route step hands the router: the game folder's store (read and written,
``fk lab`` builds share their game's) and, with ``route --reuse-lab``, the lab builds' own stores
(read only). ``locked(name)`` refuses an entry holding an entity the force can't build yet
(``fkcore.avail``). Pure, stdlib only.
"""
from __future__ import annotations

import json
import os
import re

__all__ = ["ROUTER", "router_key", "Store", "write", "store_dir", "entry_path", "module_name", "old_material",
           "old_lines", "status_lines"]

#: the router generation a stored unit was laid by: a change to what the router lays for the
#: same inside raises it, and every stored unit is laid again once (3.1: one store, one version;
#: 3.1.4: an entry holds the unit whole, its fluid nets included; 4.0: pairs, wide nets and
#: plain nets of several drivers through the lane search; 4.0.5: a pair's one-item end gets
#: its own net alone; 4.0.7: a wide net branches by a splitter to its consumer belts; 5.0-step1:
#: every plain belt net through the lane search, straight a property it honours; 5.0-step1b: a
#: tap the leg met on its own drop's hand tile is refused, the heuristic a bound at any price;
#: 5.0-step1c: reroute rounds in the lane search; 5.0-review: the machine-to-machine links
#: of step 2.2 (e1ec3c2, laid without a raise) and the review's fixes: no link from a drill,
#: 4.3.0's straight belt for the nets the lane job does not take; 5.0-overlap: template frames
#: are ground (95fbc9d), no leg over its own splitter's half, a tree never laid over itself,
#: stuck goals reached before a leg laid again after; 5.0-step2.3: a machine end's hands are
#: one of its hand options, laid by the search a leg at a time, a source's drops over both
#: lanes (the review's fit ladder is the options'); 5.0-integ: all of these in one tree, with
#: step 3 (a changed net grows by its own lane job over what stands), step 6 (one contract for
#: held, seeded, manual and kept routes; straight judged on what stands) and the judge's two
#: carriers on one tile); 5.0-w4: one builder for every lane job (``fkcore.lanejob``): a pair's,
#: a wide net's and a pin's machine ends are laid from their hand options, a plain net the
#: lane search finds no route for is laid by no other engine; 5.0-w5: k hands on a 1x1 chest
#: are the lane search's alone (the old engine no longer asked beside it), a second drop turns
#: into the first one's belt, a splitter's branch to a hand is laid only where it carries the
#: hand's share, the hand options count the edge cells the two rows share; 5.0-w6: a drill is a
#: start on its drop tile in the lane search (a row of drills one belt through their drop
#: tiles), the carry hop is the lane search's under carry prices, a source's two hands may
#: share a tunnel under it (the first onto its entrance, the second onto its exit); 5.0-w10: a
#: hand or a splitter's half on a tile another net holds pays the soft price (the claim
#: pre-pass, the ring reserve and the group try are gone), a unit is laid once more in order
#: and the cheaper kept, no splitter that halves what a machine's hands had on a first route;
#: 5.0-w11: every plain search is handed what stands in its unit as hosts (another net's free
#: lane entered, ridden and picked off, a template's feed belt of the net's own joined from the
#: side), a host's ``net=`` names its rider by lane, a unit that settled in one round is
#: tightened where a net has something to ride; 5.0-w12: a unit's nets start each alone, a
#: net's turn in a round is the cheapest of the routes known for it (over priced ground, on the
#: other nets' routes as hosts, remembered), a tunnel pays under another net's tunnel, only
#: the nets that still clash are laid again on hard ground, a net takes back a route known
#: for it with the nets in its way laid again where the unit gets cheaper; 5.0-w13: the ladder's
#: climb per unit (rungs 1 to 4); 5.0-w14: no ``route --m2m`` (a many-to-many net above a lane is
#: laid by the lane search like any other), the ladder's width and tier rungs where a
#: designer turns them on (runs added by the lane search, a faster tier on the carriers asked
#: more than theirs carries); 5.0-w16: the old engines are deleted (the tile-state tree, the hub,
#: 4.3.0's straight belt), and a unit's key no longer names the count per machine they were handed;
#: 5.0-w16.1: the hand-only tap looks as far as a long hand reaches (a belt three tiles off a
#: machine), where W9's window stopped at a short hand's; 5.0-w16.2: a plain net's drop
#: loads are counted on the lanes the drops hold in the tree as it stands (a belt turned into
#: a drop-fed belt moves the drop's lane), so a chest's hands spread over both lanes again;
#: 5.0-w16.3: a first leg that closes with nothing to go on from is searched again with that
#: end later (burner_row's fuel), and a ribbon's loose belt ends pointing into no belt of the ribbon;
#: 5.0-w16.4: route --cost's second search (tunnels under what stands only) is gone, a net with
#: open-ground tunnels is the one lane search; 5.0-w16.5: the judge the ladder climbs by holds
#: sinks without a rate that share an item to their shares (a pool's figure over all the
#: pool's sinks: a field's first lab asked every lab's packs) and serves an overflow chest last;
#: 5.0-w16.6: a short row of a net the source writes `limited` is the design's, so the ladder
#: climbs no rung for it (belt-switch's `take` kept a second hand that brought less steel);
#: 5.0-w16.7: the ladder lays a link too short for its flow again with a belt leg beside the
#: link's hands (rung 1 alone, rung 4 with the nets around both machines), kept when the judge's
#: rate rises; 5.0-w16.8: the judge's hands bound holds one hand an edge tile, inside the frame
#: of the net's unit, and a hand at capacity at a hold asked past that bound is the design's row
#: (no rung is climbed for a chest with too few sides); 5.0-w16.9: a through belt a cell's
#: machines add to (a stack cell's pass-through port) is kept off the lane they drop on where
#: the two together are more than one lane carries: the machines' tree first, the belt end
#: side-loaded onto its other lane (plastic-cell's four cells put 8/s on one 7.5/s lane);
#: 5.0-w16.10: a machine one long hand serves (its flow at most a long hand's rate, or no rate
#: asked of it) has the long hand priced against the short one and the belts in one search,
#: consumer and driver alike; short hands first is kept for the machine a long hand would
#: leave short (compact-mall's iron ran round both machine rows for 22 fast hands);
#: 5.0-w16.11: a driver machine a set of long hands side by side serves (two carry 2.4/s) has
#: the set priced the same way, laid whole or not started (red-chain's plastic plants: a fast
#: hand on the far side and seven belts round, where two long hands over the coal belt do it);
#: 5.0-w16.12: a net of several machine drivers with a belt end to reach has each of them
#: lead its tree once, and the cheapest tree that leaves no machine with less is laid (shape's
#: gears: the trunk on the port's row from the nearer machine, 19 belts for 20);
#: 5.0-w16.13: host and rider change places where the unit gets cheaper
#: (``unitroute.swap``), and a ride remembered from an earlier search is judged on the lane
#: trace of the ground it is taken on (``UnitState.sound``: line11's gears and circuits no
#: longer end on one lane in some orders);
#: 5.0-w16.14 (review, sink-driver): a start two rows give (two hands on one state) is laid
#: as the row the leg was priced at; no new belt on the tile ahead of an open end of the
#: net's own tree but that end's own next belt, and no leg ends pointing into the tree
#: (``LaneTree.fronts``, kernel 0.5.9); under ``carry`` a hop's room is asked of the goal a
#: leg ends at (``_leg_room``), not of the least of its targets;
#: 5.0-w16.15 (review, rides after a re-lay): a net that stood on carriers of a net laid again
#: in the standing pass is judged again (``route._standing``); a tap is met where its last hand
#: picks, not at a tail past it (``lanesearch._path_tree``); the route a search just found is
#: kept among the known (``UnitState.learn``);
#: 5.0-w16.16 (review, growth over what stands): a growth's judge knows the nets that ride the
#: net's belts, a new branch leaves where no rider is aboard, and a net with nowhere else to
#: branch (or that rides another net's belt) is laid again whole (``route._grow_net``);
#: 5.0-w16.17 (review, growth over what stands): a new end whose belt end's tile another net's
#: carrier holds is entered from a clear side, that tile kept blocked (``route._grow_net``);
#: 5.0-w16.18 (review, growth over what stands): an end that stands with fewer hands than one
#: of its options is filled as a first route fills it, a consumer's and a driver's alike
#: (``lanesearch._route_tree``);
#: 5.0-w16.19 (review, growth over what stands): a seed's growth that joins the ends past the
#: seed (fed by nothing) is none for a net on one belt, laid through it piece by piece; other
#: kinds say so on their line (``route._grow_net``)
#: 5.0-w16.20 (review, store and keys): the key holds the rate model's asks of the unit's
#: machines and the force's hand sizes (``route._asks_part``); 12-08: an entry keeps no climb
#: (the router's climb is gone);
#: 5.0-w16.21 (review, nets that fail where main routes): a tap's tail past its last pickup is
#: taken up in the tree, and its end is asked what a leg's end is (``lanesearch._tail_from``);
#: 5.0-w16.22: a driver that reaches no stem of the first driver's tree leads in its place
#: (``lanesearch._route_net``, ``LaneTree.apart``);
#: 5.0-w16.23 (review, balancers; w16.15 on its side branch): a ``balance`` net lays no splitter
#: (``NetJob.even``); a tail cut off a leaf never leaves it pointing into its own tree
#: (``route._cut_feeds_own``); a refused leg is searched again from each start with its own tile
#: shut (``_leg_clear``); 5.0-w16.24 (test round 1, hand options): the negotiation compares what
#: a net leaves short by the machines short and then what they lack in items/s (``route._lack``),
#: not the count alone; 5.0-w16.25 (test round 2, hand options): a machine the both-rows retry
#: still leaves short is searched once more laid towards its cheapest option
#: (``route._lane_job``); 5.0 (the release, 12-08): a seeded net is grown from its seed, never
#: planned into a ribbon (``route._route_layout``), so a stored unit with a seeded wide net is
#: laid again once; 5.0.1 (Rory 12-08: "put nets where they go"): a paired pair's makers each onto
#: their own lane, and no route puts an item on another net's lane (``route._judge``), so a unit
#: stored by an earlier 5.0 router, which may mix lanes, is laid again once; 5.0.2 (pair-join,
#: exp10): a lane pair's starts take the lanes the trace or a one-item in-port gives them, a
#: maker drops onto a host stretch its tree rides, a net `any` joins wherever it reaches a
#: consumer, and seeds of a pair's nets stand, so every stored unit is laid again once; 5.2.1
#: (inserter moves, kernel 0.5.14): a hand off a belt onto a new belt (``carry``) and a long
#: hand's branch and hop over what lies between (``long_carry``) are moves by default, so every
#: stored unit is laid again once
ROUTER = "5.2.1"


def router_key():
    """What a stored unit is laid by: ``ROUTER`` and the toolkit's code (``stepstore.code_key``),
    so a change to the router lays every stored unit again once whether or not ROUTER was
    raised: a warm build lays what a cold one does (SPEC U1)."""
    from . import stepstore
    return f"{ROUTER}+{stepstore.code_key()[:12]}"


def store_dir(out):
    """The store under a game folder's ``out``."""
    return os.path.join(out, "compiled")


def entry_path(store, module, key):
    """``module``'s entry under ``key`` in the store folder ``store`` (``store_dir``)."""
    return os.path.join(store, module_name(module), f"{key}.json")


def module_name(module):
    """A module's name as its folder: anything a file name won't take becomes ``_``."""
    return re.sub(r"[^A-Za-z0-9_.-]", "_", str(module or "")) or "_"


class Store:
    """The compile store a route step reads and writes: the store folder ``dir`` (``out/compiled``,
    read and written) and ``more`` (other builds' store folders, read only). Names are listed
    once per module and folder, entries are read once (a megabase's ~700 units once opened a
    file each for every miss)."""

    def __init__(self, dir, more=(), locked=None, held=False):
        self.dir = os.path.abspath(dir) if dir else None
        self.more = [os.path.abspath(d) for d in more if d]
        self.locked = locked
        #: True: ``save`` and ``current`` are kept here (``take``) and the caller writes them
        #: (``write``); False: they are written as they are made
        self.held = held
        self.refused = {}            # (module, key) -> the names the force can't build
        self._names = {}             # (store folder, module) -> the file names in that folder
        self._data = {}              # an entry's path -> what it holds
        self._current = {}           # module -> the key its ``current`` names, as read
        self._old = None             # ``old_lines`` as read
        self._writes = {}            # held: entry path -> the entry
        self._points = {}            # held: module -> the key ``current`` is to name

    def read(self, modules):
        """Read every entry of ``modules`` in every folder, each module's ``current`` and the
        old stores' line now, so the calls after this read no file for them. -> self"""
        for module in modules:
            for store in self.dirs:
                for name in sorted(self._listed(store, module)):
                    if name.endswith(".json"):
                        self._read(os.path.join(store, module_name(module), name))
            self._current[module] = current(self.out, module) if self.out else None
        self._old = old_lines(self.out) if self.out else []
        return self

    def current(self, module):
        """The key ``module``'s ``current`` names: the one this store pointed it at, else as
        read, else on disk. None: no entry."""
        if module in self._points:
            return self._points[module]
        if module in self._current:
            return self._current[module]
        return current(self.out, module) if self.out else None

    def old(self):
        """``old_lines`` of the folder (as read, when ``read`` ran)."""
        if self._old is not None:
            return list(self._old)
        return old_lines(self.out) if self.out else []

    def take(self):
        """What a held store was given since the last ``take``: ({entry path: entry},
        {module: key}). ``write`` writes it."""
        got = (dict(self._writes), dict(self._points))
        self._writes.clear()
        self._points.clear()
        return got

    @property
    def dirs(self):
        return ([self.dir] if self.dir else []) + self.more

    @property
    def out(self):
        """The game folder's ``out`` the store lies under, or None."""
        return os.path.dirname(self.dir) if self.dir else None

    def _listed(self, store, module):
        got = self._names.get((store, module))
        if got is None:
            try:
                got = set(os.listdir(os.path.join(store, module_name(module))))
            except OSError:
                got = set()
            self._names[(store, module)] = got
        return got

    def find(self, module, key):
        """The path of ``module``'s entry under ``key`` in the first folder that has it, or
        None."""
        for store in self.dirs:
            if f"{key}.json" in self._listed(store, module):
                return entry_path(store, module, key)
        return None

    def _read(self, path):
        """An entry's JSON, read once; None when it can't be read."""
        data = self._data.get(path)
        if data is None:
            try:
                with open(path, encoding="utf-8") as fh:
                    data = self._data[path] = json.load(fh)
            except (OSError, ValueError):
                return None
        return data

    def inputs(self, module, key):
        """The stored ``inputs`` of ``module`` under ``key`` ({} when none), whatever ROUTER laid
        it: what the key covered, for the reader (``route._store_differs``)."""
        path = self.find(module, key)
        if path is None:
            return {}
        data = self._read(path)
        return (data or {}).get("inputs") or {}

    def load(self, module, key):
        """The stored ``nets`` of ``module`` under ``key`` (the unit's unturned frame terms), or
        None: not stored, laid by another ROUTER, or holding an entity the force can't build
        (``refused``)."""
        path = self.find(module, key)
        if path is None:
            return None
        data = self._read(path)
        if not isinstance(data, dict) or data.get("router") != router_key():
            return None
        nets = data.get("nets") or {}
        if self.locked is not None:
            bad = sorted({e[1] for ents in nets.values() for e in ents if self.locked(e[1])})
            if bad:
                self.refused[(module, key)] = bad
                return None
        self._point(module, key)
        return nets

    def save(self, module, key, unit, nets, inputs=None):
        """Write ``module``'s entry under ``key`` (``nets`` in the unit's frame terms). -> 1 when
        written, 0 when the store has it, is read only or can't be written."""
        if self.dir is None or self.find(module, key) is not None:
            return 0
        path = entry_path(self.dir, module, key)
        data = {"router": router_key(), "module": module, "key": key, "unit": unit,
                "inputs": inputs or {}, "nets": nets}
        if self.held:
            self._writes[path] = data
            self._data[path] = data
        elif not _write_entry(path, data):
            return 0
        self._listed(self.dir, module).add(f"{key}.json")
        self._point(module, key)
        return 1

    def _point(self, module, key):
        """``current``: the key the last build wrote or laid from."""
        if self.dir is None:
            return
        if self.held:
            self._points[module] = key
            return
        _write_point(self.dir, module, key)


def write(dir, writes, points):
    """Write what a held store was given (``Store.take``) into the store folder ``dir``."""
    for path, data in writes.items():
        _write_entry(path, data)
    if dir:
        for module, key in points.items():
            _write_point(dir, module, key)


def _write_entry(path, data):
    """One entry, whole or not at all. -> True when written."""
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = f"{path}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh)
        os.replace(tmp, path)
    except OSError:
        return False
    return True


def _write_point(dir, module, key):
    try:
        path = os.path.join(dir, module_name(module), "current")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(key + "\n")
    except OSError:
        pass


def current(out, module):
    """The key ``module``'s ``current`` points at, or None."""
    try:
        with open(os.path.join(store_dir(out), module_name(module), "current"),
                  encoding="utf-8") as fh:
            return fh.read().strip() or None
    except OSError:
        return None


def modules(out):
    """{module: [keys]} of the store under ``out``."""
    root = store_dir(out)
    got = {}
    try:
        names = sorted(os.listdir(root))
    except OSError:
        return got
    for name in names:
        folder = os.path.join(root, name)
        if os.path.isdir(folder):
            got[name] = sorted(f[:-5] for f in os.listdir(folder) if f.endswith(".json"))
    return got


def old_material(out):
    """(entries of the 2.1.31 router store, entries of the 3.0 design store) under ``out``:
    neither is read."""
    flat = 0
    try:
        flat = sum(1 for f in os.listdir(store_dir(out)) if f.endswith(".json"))
    except OSError:
        pass
    old = 0
    root = os.path.join(out, "design", "modules")
    for _here, _dirs, files in os.walk(root):
        old += sum(1 for f in files if f.endswith(".fkp"))
    return flat, old


def old_lines(out):
    """One line when an old store lies under ``out``, else none."""
    flat, old = old_material(out)
    if not flat and not old:
        return []
    parts = []
    if flat:
        parts.append(f"{flat} of the 2.1 router store (out/compiled/*.json)")
    if old:
        parts.append(f"{old} of the 3.0 design store (out/design/modules)")
    return [f"compiled  old entries not read, reference only: {' and '.join(parts)}; the 3.1 "
            f"store is out/compiled/<module>/<key>.json (router {ROUTER})"]


def status_lines(out):
    """``fk status``: the store's modules, their entries and current keys."""
    mods = modules(out)
    if not mods:
        return [f"compiled: no store yet ({store_dir(out)})"]
    total = sum(len(k) for k in mods.values())
    lines = [f"compiled: {len(mods)} module{'s' if len(mods) != 1 else ''}, "
             f"{total} entr{'ies' if total != 1 else 'y'} (router {ROUTER}) in {store_dir(out)}"]
    for name, keys in mods.items():
        cur = current(out, name)
        lines.append(f"  {name}: {len(keys)} entr{'ies' if len(keys) != 1 else 'y'}"
                     + (f", current {cur}" if cur else ""))
    lines += [f"  {ln.split('  ', 1)[1]}" for ln in old_lines(out)]
    return lines

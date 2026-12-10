//! The lane-state search: fkcore.lanesearch._leg_py, step for step (PLAN-4.0 N1).
//!
//! A state is (x, y, h, ex, L, R): steiner's belt state and what the belt's two lanes hold, as
//! small ids. No lane rule lives here: the moves are `physics::table()`'s (the lane physics
//! taken once at import), and every entry into a tree's or a host's belt comes precomputed from
//! Python with the move kind the table gives it. The heap orders entries as Python's `(f, -g, state)`
//! tuple does and costs are summed in the same order, so the kernel returns the same path.
use pyo3::prelude::*;
use rustc_hash::{FxHashMap, FxHashSet};
use std::cmp::Ordering;
use std::collections::BinaryHeap;
use std::sync::atomic::{AtomicU64, Ordering as AO};

/// 0.5.13: counters for profiling (``fkroute.lane_stats()``: legs, states closed, entries
/// pushed, legs that ran to the limit or the cut); they change nothing a leg does
static LEGS: AtomicU64 = AtomicU64::new(0);
static POPS: AtomicU64 = AtomicU64::new(0);
static PUSHES: AtomicU64 = AtomicU64::new(0);
static LIMITED: AtomicU64 = AtomicU64::new(0);

#[pyfunction]
pub fn lane_stats() -> (u64, u64, u64, u64) {
    (LEGS.load(AO::Relaxed), POPS.load(AO::Relaxed), PUSHES.load(AO::Relaxed), LIMITED.load(AO::Relaxed))
}

use crate::grid::NativeGrid;
use crate::physics::{self, Physics};
use crate::{DX, DY};

type T = (i64, i64);
type St = (i64, i64, i64, i64, i64, i64); // x, y, heading, exited an underground, L, R

const EMPTY: i64 = 0;
// the move codes (lanesearch.STEP ..)
const STEP: i64 = 0;
const JUMP: i64 = 1;
const STUB: i64 = 2;
const ENTER: i64 = 3;
const RIDE: i64 = 4;
const LEAVE: i64 = 5;
const ATTACH: i64 = 6;
/// 0.5.14 (lanesearch.HOP, 5.0.30): a long hand's hop in the middle of a leg
const HOP: i64 = 8;
const VIA_SIDE: i64 = 4; // lanephys.VIAS.index("side")
const VIA_STRAIGHT: i64 = 0;

struct Entry {
    hn: i64,
    ex: i64,
    via: i64,
    ug: i64,
    content: (i64, i64),
    ok: i64,
    kind: i64, // 0 the tree (an attachment), 1 a host (a ride begins)
}

struct Hop {
    next: T,
    via: i64,
    hn: i64,
    ug: i64,
    ex: i64,
    content: (i64, i64),
}

enum Goal {
    Fixed { x: i64, y: i64, edir: i64, need: (i64, i64) },
    Tap { x0: i64, y0: i64, x1: i64, y1: i64 },
    Way { x: i64, y: i64, edir: i64, need: (i64, i64) }, // lanesearch.Way: a waypoint (edir -1: any heading)
}

impl Goal {
    #[inline]
    fn h(&self, x: i64, y: i64) -> i64 {
        match *self {
            Goal::Fixed { x: tx, y: ty, .. } | Goal::Way { x: tx, y: ty, .. } => (x - tx).abs() + (y - ty).abs(),
            Goal::Tap { x0, y0, x1, y1 } => {
                let dx = (x0 - x).max(0).max(x - (x1 - 1));
                let dy = (y0 - y).max(0).max(y - (y1 - 1));
                (dx + dy - 3).max(0)
            }
        }
    }
}

struct HeapEntry {
    f: f64,
    ng: f64,
    st: St,
    /// -1, or the tap goal this entry ends the leg at (0.5.4: a tap met at a price)
    term: i64,
}

impl PartialEq for HeapEntry {
    fn eq(&self, o: &Self) -> bool {
        self.cmp(o) == Ordering::Equal
    }
}
impl Eq for HeapEntry {}
impl PartialOrd for HeapEntry {
    fn partial_cmp(&self, o: &Self) -> Option<Ordering> {
        Some(self.cmp(o))
    }
}
impl Ord for HeapEntry {
    // BinaryHeap pops the largest: reverse Python's min-heap order on (f, -g, state).
    fn cmp(&self, o: &Self) -> Ordering {
        o.f.partial_cmp(&self.f)
            .unwrap_or(Ordering::Equal)
            .then_with(|| o.ng.partial_cmp(&self.ng).unwrap_or(Ordering::Equal))
            .then_with(|| o.st.cmp(&self.st))
            .then_with(|| o.term.cmp(&self.term))
    }
}

/// lanesearch.lanes_ok: does a belt holding (L, R) meet `need` for net `me` (-1 ANY, -2
/// PENDING: the net itself or nothing yet).
#[inline]
fn lanes_ok(need: (i64, i64), l: i64, r: i64, me: i64) -> bool {
    for (n, have) in [(need.0, l), (need.1, r)] {
        if n == -1 {
            continue;
        }
        if n == EMPTY {
            if have != EMPTY {
                return false;
            }
        } else if n == me {
            if have != me {
                return false;
            }
        } else if n == -2 {
            if have != EMPTY && have != me {
                return false;
            }
        } else if have != EMPTY && have != n {
            return false;
        }
    }
    true
}

struct Lane<'a> {
    grid: &'a NativeGrid,
    extra: FxHashSet<T>,
    tspans: [FxHashSet<T>; 2],
    entries: FxHashMap<(T, i64), Entry>,
    hops: FxHashMap<T, Vec<Hop>>, // every host tile, a chain's end with no hop
    leaves: FxHashMap<T, T>,
    goals: Vec<Goal>,
    attach: FxHashSet<T>,
    no_turn: FxHashSet<St>,
    no_jump: FxHashSet<St>, // start states that stay plain belts (a stub's target)
    taken: FxHashSet<T>, // tiles the net rides already: a forward leg does not ride into them
    fronts: FxHashMap<T, T>, // 0.5.9: the tile ahead of an open end of the tree -> that end's tile
    me: i64,
    phys: &'static Physics,
    belt: f64,
    turn: f64,
    ug: f64,
    ride: f64,
    max_ug: i64,
    hscale: f64,
    /// 0.5.11: the grid's box (x0, y0, x1, y1), or None (an unbounded grid), and per tile of the
    /// box what this leg asks of it (the ``F_`` bits): one array read where every pop and push
    /// asked several hash sets the same questions
    bx: Option<(i64, i64, i64, i64)>,
    flags: Vec<u8>,
}

const F_BLOCKED: u8 = 1; // the grid's or ``extra``'s
const F_ENTRY: u8 = 2; // an entry (of any heading) is there
const F_HOP: u8 = 4; // a host's tile
const F_FIXED: u8 = 8; // a Fixed goal's tile
const F_ATTACH: u8 = 16;
const F_FRONT: u8 = 32; // a key of ``fronts``

impl Lane<'_> {
    /// _Spec.merge: (L, R) after a feed holding `lanes` enters a carrier holding `content` by
    /// move `via`; None where a lane would hold two ids, the net's own items land nowhere, or
    /// the move blocks a lane that carries something (an underground's closed side).
    fn merge(&self, via: i64, src: i64, dst: i64, ug: i64, lanes: (i64, i64), content: (i64, i64)) -> Option<(i64, i64)> {
        let mv = self.phys.moves(via as usize, src as u8, dst as u8, ug == 1)?;
        if let Some(b) = mv.blocked {
            let held = if b == 0 { lanes.0 } else { lanes.1 };
            if held != EMPTY {
                return None;
            }
        }
        let mut out = [content.0, content.1];
        let mut mine = false;
        for &(a, b, _rank) in &mv.edges {
            let v = if a == 0 { lanes.0 } else { lanes.1 };
            if v == EMPTY {
                continue;
            }
            let slot = out[b as usize];
            if slot != EMPTY && slot != v {
                return None;
            }
            out[b as usize] = v;
            if v == self.me {
                mine = true;
            }
        }
        if mine { Some((out[0], out[1])) } else { None }
    }

    /// lanesearch._received: a bit per target lane the move lands the net's items on.
    fn received(&self, via: i64, src: i64, dst: i64, ug: i64, lanes: (i64, i64)) -> i64 {
        let mut bits = 0;
        if let Some(mv) = self.phys.moves(via as usize, src as u8, dst as u8, ug == 1) {
            for &(a, b, _rank) in &mv.edges {
                let v = if a == 0 { lanes.0 } else { lanes.1 };
                if v == self.me {
                    bits |= 1 << b;
                }
            }
        }
        bits
    }

    #[inline]
    fn idx(&self, t: T) -> Option<usize> {
        match self.bx {
            Some((x0, y0, x1, y1)) if x0 <= t.0 && t.0 < x1 && y0 <= t.1 && t.1 < y1 => {
                Some(((t.1 - y0) * (x1 - x0) + (t.0 - x0)) as usize)
            }
            _ => None,
        }
    }

    /// The ``F_`` bits of tile ``t``: from the array inside the box, else asked of the sets
    #[inline]
    fn flag(&self, t: T) -> u8 {
        if let Some(i) = self.idx(t) {
            return self.flags[i];
        }
        self.flag_slow(t)
    }

    fn flag_slow(&self, t: T) -> u8 {
        let mut f = 0u8;
        if self.grid.blocked(t) || self.extra.contains(&t) {
            f |= F_BLOCKED;
        }
        if (0..4).any(|d| self.entries.contains_key(&(t, d))) {
            f |= F_ENTRY;
        }
        if self.hops.contains_key(&t) {
            f |= F_HOP;
        }
        if self.goals.iter().any(|g| matches!(*g, Goal::Fixed { x, y, .. } if (x, y) == t)) {
            f |= F_FIXED;
        }
        if self.attach.contains(&t) {
            f |= F_ATTACH;
        }
        if self.fronts.contains_key(&t) {
            f |= F_FRONT;
        }
        f
    }

    fn fill_flags(&mut self) {
        let Some((x0, y0, x1, y1)) = self.grid.bbox else { return };
        let mut flags: Vec<u8> = self.grid.dense().iter().map(|&b| if b { F_BLOCKED } else { 0 }).collect();
        self.bx = Some((x0, y0, x1, y1));
        let w = x1 - x0;
        let mut set = |t: T, f: u8| {
            if x0 <= t.0 && t.0 < x1 && y0 <= t.1 && t.1 < y1 {
                flags[((t.1 - y0) * w + (t.0 - x0)) as usize] |= f;
            }
        };
        for &t in &self.extra {
            set(t, F_BLOCKED);
        }
        for &(t, _d) in self.entries.keys() {
            set(t, F_ENTRY);
        }
        for &t in self.hops.keys() {
            set(t, F_HOP);
        }
        for g in &self.goals {
            if let Goal::Fixed { x, y, .. } = *g {
                set((x, y), F_FIXED);
            }
        }
        for &t in &self.attach {
            set(t, F_ATTACH);
        }
        for &t in self.fronts.keys() {
            set(t, F_FRONT);
        }
        self.flags = flags;
    }

    #[inline]
    fn blocked(&self, t: T) -> bool {
        self.flag(t) & F_BLOCKED != 0
    }

    /// lanesearch._meet_hit: a state turning into a Fixed end with the net on both lanes, where
    /// `need` names another net of the job: a side-load from the free flank (the table's move)
    /// would put this net on its lane alone, and no host stands behind the end to feed it.
    fn meet_hit(&self, need: (i64, i64), st: St, edir: i64, came: i64) -> bool {
        let (x, y, d, ex, l, r) = st;
        let me = self.me;
        if came != STEP || d == edir || ex != 0 || l != me || r != me {
            return false;
        }
        let other = |n: i64| n > 0 && n != me && n != 255;
        if !other(need.0) && !other(need.1) {
            return false;
        }
        match self.merge(VIA_SIDE, d, edir, 1, (l, r), (EMPTY, EMPTY)) {
            Some(got) if lanes_ok(need, got.0, got.1, me) => {}
            _ => return false,
        }
        let du = d as usize;
        let eu = edir as usize;
        let flank = (x + DX[du], y + DY[du]);
        let behind = (x - DX[eu], y - DY[eu]);
        !self.blocked(flank) && !self.hops.contains_key(&behind)
    }
}

/// 0.5.13: one record a state (it was three maps: g, parent and done), updated exactly as
/// the three were, so the same states pop and the same parents are traced
struct Node {
    g: f64,
    parent: Option<(St, i64)>,
    done: bool,
}

type Nodes = FxHashMap<St, Node>;

fn trace(nodes: &Nodes, mut st: St) -> Vec<(St, i64)> {
    let mut out = Vec::new();
    loop {
        match nodes.get(&st).and_then(|n| n.parent) {
            Some((p, how)) => {
                out.push((st, how));
                st = p;
            }
            None => {
                out.push((st, -1));
                break;
            }
        }
    }
    out.reverse();
    out
}

/// No two pieces of a leg on one tile: its states' tiles and the stubs' behind them
/// (``lanesearch._tiles_apart``).
fn tiles_apart(p: &[(St, i64)]) -> bool {
    let mut tiles: Vec<T> = p.iter().map(|(q, _)| (q.0, q.1)).collect();
    for (q, how) in p.iter() {
        if *how == STUB {
            let hu = q.2 as usize;
            tiles.push((q.0 - DX[hu], q.1 - DY[hu]));
        }
    }
    // 0.5.14: a hop's hand, and the tile ahead of the belt it picks from
    for w in p.windows(2) {
        let (a, b) = (w[0].0, w[1].0);
        if w[1].1 == HOP {
            tiles.push(((a.0 + b.0).div_euclid(2), (a.1 + b.1).div_euclid(2)));
            let au = a.2 as usize;
            tiles.push((a.0 + DX[au], a.1 + DY[au]));
        }
    }
    let n = tiles.len();
    let set: FxHashSet<T> = tiles.into_iter().collect();
    set.len() == n
}

#[inline]
fn push(
    heap: &mut BinaryHeap<HeapEntry>,
    nodes: &mut Nodes,
    st: St,
    prev: St,
    how: i64,
    cost: f64,
    h: f64,
) {
    let n = nodes.entry(st).or_insert(Node { g: f64::INFINITY, parent: None, done: false });
    if cost < n.g {
        n.g = cost;
        n.parent = Some((prev, how));
        heap.push(HeapEntry { f: cost + h, ng: -cost, st, term: -1 });
        PUSHES.fetch_add(1, AO::Relaxed);
    }
}

/// One A* of the lane-state search (lanesearch._leg_py) -> ([(state, move)], goal index or -1
/// for an attachment, cost) or None.
///
/// `entries`: (tile, src heading, hn, ex, via, ug, L, R, down_ok bits, kind); `host_tiles`:
/// every host's tile (a state there rides); `hops`: (tile, next, via, hn, ug, ex, L, R); `leaves`: (the free tile a host chain ends into, the chain's
/// end); `goals`: (0, x, y, edir, needL, needR) fixed, (1, x0, y0, x1, y1, 0) tap or (2, x, y,
/// edir or -1, needL, needR) a waypoint;
/// `no_turn`: start states that may not turn on their first step (a drop root: its lane
/// depends on its heading); `no_jump`: start states that may not start a tunnel (a stub's
/// target stays a plain belt); `taken`: tiles no hop may ride into; `costs`: (belt, turn, ug,
/// ride, max_ug, the heuristic's price of a tile); `no_stub`: no stub move this leg (a net that
/// must keep both lanes); `tap_goal(i, path)`: the Python tap goal test (0.5.4, router 5.0
/// step 2.3: it answers None, no hit, or the hit's price: 0 ends the leg there as before, more
/// goes on the heap as a terminal entry and ends the leg when it is popped); `straight` (0.5.3,
/// router 5.0): the net is straight, so no state turns and a belt end is met only heading the
/// way it leaves. The moves are `physics::table()`'s: `fkroute.physics` must have run.
///
/// 0.5.9 (`fronts`, lanesearch's `LaneTree.fronts`): (the tile ahead of an open end of the
/// tree, that end's tile). The game feeds a belt laid there from that end, so a step lays one
/// only from the end's own tile (its continuation), and no stub's empty belt and no tunnel's
/// exit stands there.
///
/// 0.5.10 (`alias`, lanesearch's `Hosts.alias`): (goal index, host tiles) the net's own belts
/// that stand behind a Fixed belt end; a state that entered or rode a host onto one of them
/// meets that end with its lanes as they are (the net aboard there runs into it).
///
/// 0.5.12 (`cut`): the states a leg closes after its first refused hit (a path that ran over
/// itself) before it gives up, with the answer 0.5.5 gives (0: on to `limit`).
///
/// 0.5.5: where no leg is found and a hit was refused on the way because its path ran over
/// itself (`tiles_apart`), the answer is an empty path with goal -2 in place of None: the
/// states that path went through are closed, so another start may still have a leg
/// (`lanesearch._leg_clear` then asks each start alone).
#[pyfunction]
#[pyo3(signature = (grid, extra, tspan0, tspan1, starts, entries, host_tiles, hops, leaves, goals,
                    targets, attach, no_turn, no_jump, taken, me, costs, limit, no_stub, tap_goal,
                    straight=false, fronts=Vec::new(), alias=Vec::new(), cut=0, hop=None))]
#[allow(clippy::too_many_arguments, clippy::type_complexity)]
pub fn lane_astar<'py>(
    grid: &Bound<'py, NativeGrid>,
    extra: Vec<T>,
    tspan0: Vec<T>,
    tspan1: Vec<T>,
    starts: Vec<(St, f64)>,
    entries: Vec<(T, i64, i64, i64, i64, i64, i64, i64, i64, i64)>,
    host_tiles: Vec<T>,
    hops: Vec<(T, T, i64, i64, i64, i64, i64, i64)>,
    leaves: Vec<(T, T)>,
    goals: Vec<(u8, i64, i64, i64, i64, i64)>,
    targets: Vec<usize>,
    attach: Vec<T>,
    no_turn: Vec<St>,
    no_jump: Vec<St>,
    taken: Vec<T>,
    me: i64,
    costs: (f64, f64, f64, f64, i64, f64),
    limit: usize,
    no_stub: bool,
    tap_goal: &Bound<'py, PyAny>,
    straight: bool,
    fronts: Vec<(T, T)>,
    alias: Vec<(usize, Vec<T>)>,
    cut: usize,
    hop: Option<(f64, Vec<i64>, bool)>,
) -> PyResult<Option<(Vec<(St, i64)>, i64, f64)>> {
    LEGS.fetch_add(1, AO::Relaxed);
    let goals: Vec<Goal> = goals
        .into_iter()
        .map(|(k, a, b, c, d, e)| {
            if k == 0 {
                Goal::Fixed { x: a, y: b, edir: c, need: (d, e) }
            } else if k == 2 {
                Goal::Way { x: a, y: b, edir: c, need: (d, e) }
            } else {
                Goal::Tap { x0: a, y0: b, x1: c, y1: d }
            }
        })
        .collect();
    let alias: FxHashMap<usize, FxHashSet<T>> =
        alias.into_iter().map(|(i, ts)| (i, ts.into_iter().collect())).collect();
    if targets.iter().any(|&i| i >= goals.len()) {
        return Err(pyo3::exceptions::PyValueError::new_err("targets: out of range"));
    }
    let phys = physics::table()
        .ok_or_else(|| pyo3::exceptions::PyValueError::new_err("lane_astar: fkroute.physics has not taken the table"))?;
    let mut hop_map: FxHashMap<T, Vec<Hop>> = FxHashMap::default();
    for t in host_tiles {
        hop_map.entry(t).or_default();
    }
    for (t, next, via, hn, ug, ex, l, r) in hops {
        hop_map.entry(t).or_default().push(Hop { next, via, hn, ug, ex, content: (l, r) });
    }
    let (belt, turn, ug, ride, max_ug, hscale) = costs;
    let mut s = Lane {
        grid: grid.get(),
        extra: extra.into_iter().collect(),
        tspans: [tspan0.into_iter().collect(), tspan1.into_iter().collect()],
        entries: entries
            .into_iter()
            .map(|(t, src, hn, ex, via, ug, l, r, ok, kind)| ((t, src), Entry { hn, ex, via, ug, content: (l, r), ok, kind }))
            .collect(),
        hops: hop_map,
        leaves: leaves.into_iter().collect(),
        goals,
        attach: attach.into_iter().collect(),
        no_turn: no_turn.into_iter().collect(),
        no_jump: no_jump.into_iter().collect(),
        taken: taken.into_iter().collect(),
        fronts: fronts.into_iter().collect(),
        me,
        phys,
        belt,
        turn,
        ug,
        ride,
        max_ug,
        hscale,
        bx: None,
        flags: Vec::new(),
    };
    s.fill_flags();
    let s = s;
    let mut entry_tiles: Vec<T> = s.entries.iter().filter(|(_, e)| e.kind == 0).map(|((t, _), _)| *t).collect();
    entry_tiles.sort();
    entry_tiles.dedup();
    // 0.5.6 (the finish, W11): a host tile is somewhere a leg may be heading too. The
    // heuristic keeps the belt price per tile (hscale) and takes the nearest of the goals,
    // the tree's entries and the tiles beside a host, where it took the ride price for every
    // tile once any host stood (a search with hosts was near enough a flood)
    let mut host_h: Vec<T> = s.hops.keys().copied().collect();
    host_h.sort();
    // the heuristic is a function of the tile alone, and a tile is pushed as many states
    // (headings, lanes, an exit) many times over: each tile's value is worked out once
    // (0.5.11; it scans every target, entry and host tile)
    let hh_raw = |x: i64, y: i64| -> f64 {
        let mut best = i64::MAX;
        for &i in &targets {
            best = best.min(s.goals[i].h(x, y));
        }
        for t in &entry_tiles {
            best = best.min((x - t.0).abs() + (y - t.1).abs());
        }
        for t in &host_h {
            best = best.min(((x - t.0).abs() + (y - t.1).abs() - 1).max(0));
        }
        if best == i64::MAX { 0.0 } else { best as f64 * s.hscale }
    };
    let hmemo: std::cell::RefCell<FxHashMap<T, f64>> = std::cell::RefCell::new(FxHashMap::default());
    let hdense: std::cell::RefCell<Vec<f64>> = std::cell::RefCell::new(vec![f64::NAN; s.flags.len()]);
    let hh = |x: i64, y: i64| -> f64 {
        if let Some(i) = s.idx((x, y)) {
            let v = hdense.borrow()[i];
            if !v.is_nan() {
                return v;
            }
            let v = hh_raw(x, y);
            hdense.borrow_mut()[i] = v;
            return v;
        }
        if let Some(&v) = hmemo.borrow().get(&(x, y)) {
            return v;
        }
        let v = hh_raw(x, y);
        hmemo.borrow_mut().insert((x, y), v);
        v
    };
    let soft = !s.grid.soft.is_empty();
    let soft_at = |t: T| -> f64 { if soft { s.grid.soft_at(t) } else { 0.0 } };

    let mut heap: BinaryHeap<HeapEntry> = BinaryHeap::new();
    let mut nodes: Nodes = FxHashMap::default();
    for &(st, g0) in &starts {
        let n = nodes.entry(st).or_insert(Node { g: f64::INFINITY, parent: None, done: false });
        if g0 < n.g {
            n.g = g0;
            n.parent = None;
            heap.push(HeapEntry { f: g0 + hh(st.0, st.1), ng: -g0, st, term: -1 });
        }
    }
    let mut ndone: usize = 0;
    let mut refused = false;
    // 0.5.12 (`cut`): the states a leg closes after its first refused hit before it gives up
    // (0: on to the limit)
    let mut refused_at = usize::MAX;
    let none = |refused: bool| if refused { Some((Vec::new(), -2i64, 0.0f64)) } else { None };
    while let Some(HeapEntry { ng, st, term, .. }) = heap.pop() {
        let gs = -ng;
        if term >= 0 {
            // a tap met at a price: the leg ends when its terminal entry is popped
            return Ok(Some((trace(&nodes, st), term, gs)));
        }
        // (a popped entry's state always has its record: it was pushed)
        let came = {
            let n = nodes.get_mut(&st).unwrap();
            if n.done || gs > n.g {
                continue;
            }
            n.done = true;
            match n.parent {
                Some((_, how)) => how,
                None => -1,
            }
        };
        let has_parent = came != -1;
        ndone += 1;
        POPS.fetch_add(1, AO::Relaxed);
        if refused && refused_at == usize::MAX {
            refused_at = ndone;
        }
        if ndone > limit || (cut > 0 && ndone > refused_at.saturating_add(cut)) {
            LIMITED.fetch_add(1, AO::Relaxed);
            return Ok(none(refused));
        }
        let (x, y, d, ex, l, r) = st;
        let fl = s.flag((x, y));
        if fl & F_ATTACH != 0 {
            // an attachment, as a goal: no two pieces of the leg on one tile (a drop root's leg
            // that loops back over its own first tile would lay two belts there)
            let p = trace(&nodes, st);
            if tiles_apart(&p) {
                return Ok(Some((p, -1, gs)));
            }
            refused = true;
            continue;
        }
        let mut path: Option<Vec<(St, i64)>> = None;
        for &i in &targets {
            let hit = match s.goals[i] {
                Goal::Fixed { x: tx, y: ty, edir, need } => {
                    let hit = (x, y) == (tx, ty)
                        && d != (edir + 2).rem_euclid(4)
                        && (ex == 0 || d == edir)
                        && (came != STUB || d == edir)
                        && (!straight || d == edir)
                        && (lanes_ok(need, l, r, me) || s.meet_hit(need, st, edir, came));
                    if !hit && (came == ENTER || came == RIDE) && alias.get(&i).is_some_and(|a| a.contains(&(x, y))) {
                        lanes_ok(need, l, r, me)
                    } else {
                        hit
                    }
                }
                Goal::Way { x: tx, y: ty, edir, need } => {
                    (x, y) == (tx, ty) && (edir < 0 || d == edir) && lanes_ok(need, l, r, me)
                }
                Goal::Tap { .. } => {
                    if s.goals[i].h(x, y) > 0 {
                        false
                    } else {
                        let p = path.get_or_insert_with(|| trace(&nodes, st));
                        let states: Vec<St> = p.iter().map(|(q, _)| *q).collect();
                        // 0.5.4: the tap goal's price, or None; at no price the leg ends here
                        // like a belt end, at a price the hit waits on the heap
                        let r = tap_goal.call1((i, states))?;
                        if r.is_none() {
                            false
                        } else {
                            let price: f64 = r.extract()?;
                            if price > 0.0 {
                                if tiles_apart(p) {
                                    let f = gs + price;
                                    heap.push(HeapEntry { f, ng: -f, st, term: i as i64 });
                                } else {
                                    refused = true;
                                }
                                false
                            } else {
                                true
                            }
                        }
                    }
                }
            };
            if hit {
                let p = path.get_or_insert_with(|| trace(&nodes, st));
                if tiles_apart(p) {
                    return Ok(Some((p.clone(), i as i64, gs)));
                }
                refused = true;
            }
        }
        let riding = fl & F_HOP != 0;
        if riding && !s.hops[&(x, y)].is_empty() {
            for hop in &s.hops[&(x, y)] {
                if s.taken.contains(&hop.next) {
                    continue;
                }
                if let Some(lanes) = s.merge(hop.via, d, hop.hn, hop.ug, (l, r), hop.content) {
                    let ns = (hop.next.0, hop.next.1, hop.hn, hop.ex, lanes.0, lanes.1);
                    let h = hh(ns.0, ns.1);
                    push(&mut heap, &mut nodes, ns, st, RIDE, gs + s.ride, h);
                }
            }
            continue;
        }
        if riding {
            if (l != EMPTY && l != me) || (r != EMPTY && r != me) {
                continue; // passengers aboard: the ride ends here
            }
            let du = d as usize;
            let n = (x + DX[du], y + DY[du]);
            if s.leaves.get(&n) == Some(&(x, y)) {
                let cost = gs + s.belt + soft_at(n);
                let ns = (n.0, n.1, d, 0, l, r);
                let h = hh(ns.0, ns.1);
                push(&mut heap, &mut nodes, ns, st, LEAVE, cost, h);
            }
            continue;
        }
        if has_parent && fl & F_FIXED != 0 {
            continue; // nothing continues through a port's link tile
        }
        let du = d as usize;
        // an exit runs straight on; so does a drop root and a belt a stub side-loads
        let fixed_heading = straight || ex != 0 || came == STUB || came == HOP || s.no_turn.contains(&st);
        for nd in 0..4i64 {
            if fixed_heading && nd != d {
                continue;
            }
            if nd == (d + 2) % 4 {
                continue;
            }
            let ndu = nd as usize;
            let n = (x + DX[ndu], y + DY[ndu]);
            let nf = s.flag(n);
            if let Some(e) = if nf & F_ENTRY != 0 { s.entries.get(&(n, nd)) } else { None } {
                if let Some(lanes) = s.merge(e.via, nd, e.hn, e.ug, (l, r), e.content) {
                    // the entry's lanes (its ok bits) must take every lane the move lands the
                    // net's items on
                    let recv = s.received(e.via, nd, e.hn, e.ug, (l, r));
                    let ok = (0..2).all(|ln| (recv >> ln) & 1 == 0 || (e.ok >> ln) & 1 != 0);
                    if ok {
                        let cost = gs + if e.kind == 0 { 0.0 } else { s.ride };
                        let ns = (n.0, n.1, e.hn, e.ex, lanes.0, lanes.1);
                        let h = hh(ns.0, ns.1);
                        push(&mut heap, &mut nodes, ns, st, if e.kind == 0 { ATTACH } else { ENTER }, cost, h);
                    }
                }
            } else if nf & F_BLOCKED == 0 && (nf & F_FRONT == 0 || s.fronts.get(&n).map_or(true, |t| *t == (x, y))) {
                let step = s.belt + if nd != d { s.turn } else { 0.0 };
                let cost = gs + step + soft_at(n);
                let ns = (n.0, n.1, nd, 0, l, r);
                let h = hh(ns.0, ns.1);
                push(&mut heap, &mut nodes, ns, st, STEP, cost, h);
                let stubs: &[i64] = if no_stub { &[] } else { &[(nd + 1) % 4, (nd + 3) % 4] };
                for &hn in stubs {
                    let hu = hn as usize;
                    let b = (n.0 - DX[hu], n.1 - DY[hu]);
                    if s.flag(b) & (F_BLOCKED | F_FIXED | F_FRONT) != 0 {
                        continue;
                    }
                    if let Some(lanes) = s.merge(VIA_SIDE, nd, hn, 1, (l, r), (EMPTY, EMPTY)) {
                        let mut cost = gs + 2.0 * s.belt;
                        if soft {
                            cost += soft_at(n);
                            cost += soft_at(b);
                        }
                        let ns = (n.0, n.1, hn, 0, lanes.0, lanes.1);
                        let h = hh(ns.0, ns.1);
                        push(&mut heap, &mut nodes, ns, st, STUB, cost, h);
                    }
                }
            }
            // a belt a stub side-loads stays a plain belt (an entrance side-loaded loses a lane)
            if ex != 0 || nd != d || came == STUB || came == HOP || s.no_jump.contains(&st) {
                continue;
            }
            let ax = (d % 2) as usize;
            let mut seen_block = false;
            let first_blocked = s.blocked((x + DX[du], y + DY[du]));
            // (0.5.13: whether a tile 0..=j crosses a span, kept as j grows: it asked every tile
            // again for every j)
            let span_at = |q: i64| {
                let u = (x + DX[du] * q, y + DY[du] * q);
                s.grid.spans[ax].contains(&u) || s.tspans[ax].contains(&u)
            };
            let mut crossed = span_at(0) || span_at(1);
            for j in 2..=s.max_ug {
                let m = (x + DX[du] * (j - 1), y + DY[du] * (j - 1));
                let mf = s.flag(m);
                if mf & F_FIXED != 0 {
                    break;
                }
                let m_blocked = mf & F_BLOCKED != 0;
                if m_blocked {
                    seen_block = true;
                }
                let t = (x + DX[du] * j, y + DY[du] * j);
                crossed = crossed || span_at(j);
                if crossed {
                    break;
                }
                // a straight net's tunnel goes down on the tile before what it passes under and
                // comes up on the tile after, so every tile it can surface on stays for a hand
                if (seen_block || s.grid.ug_open) && s.flag(t) & (F_BLOCKED | F_FRONT) == 0
                    && (!straight || (m_blocked && first_blocked))
                {
                    let mut cost = gs + s.ug + soft_at(t);
                    // 0.5.7: a tunnel pays for every tile it covers that another net's tunnel
                    // of its axis covers this round (the tiles in ascending order, as Python
                    // sums them)
                    let ss = &s.grid.soft_spans[ax];
                    if !ss.is_empty() {
                        let mut span: Vec<T> = (0..=j).map(|q| (x + DX[du] * q, y + DY[du] * q)).collect();
                        span.sort();
                        for u in span {
                            cost += ss.get(&u).copied().unwrap_or(0.0);
                        }
                    }
                    let ns = (t.0, t.1, d, 1, l, r);
                    let h = hh(ns.0, ns.1);
                    push(&mut heap, &mut nodes, ns, st, JUMP, cost, h);
                }
            }
        }
        // 0.5.14 (lanesearch's HOP): the belt here ends, its front stays empty, and a long
        // hand two tiles on carries the net over what lies between onto a new belt
        if let Some((hop_g, ref hop_lanes, hop_open)) = hop {
            if ex == 0 && came != 7 && (l == me || r == me) && (l == EMPTY || l == me) && (r == EMPTY || r == me) {
                let f = (x + DX[du], y + DY[du]);
                if s.flag(f) & (F_BLOCKED | F_FIXED) == 0 {
                    for u in [d, (d + 1) % 4, (d + 3) % 4] {
                        let uu = u as usize;
                        let at = |k: i64| (x + DX[uu] * k, y + DY[uu] * k);
                        let (g1, q, g3, t) = (at(1), at(2), at(3), at(4));
                        if !(hop_open || s.blocked(g1) || s.blocked(g3)) {
                            continue; // a hop crosses something, as a tunnel does
                        }
                        if s.flag(q) & (F_BLOCKED | F_FIXED | F_FRONT) != 0 || s.leaves.contains_key(&q) {
                            continue;
                        }
                        if s.flag(t) & (F_BLOCKED | F_FIXED | F_FRONT) != 0 || s.leaves.contains_key(&t) {
                            continue;
                        }
                        let mut cost = gs + hop_g;
                        if soft {
                            cost += soft_at(q);
                            cost += soft_at(t);
                        }
                        for hn in 0..4i64 {
                            if hn == (u + 2) % 4 {
                                continue; // not back into the hand
                            }
                            let li = hop_lanes[(u * 4 + hn) as usize];
                            let lanes = if li == 0 { (me, EMPTY) } else { (EMPTY, me) };
                            let ns = (t.0, t.1, hn, 0, lanes.0, lanes.1);
                            let h = hh(ns.0, ns.1);
                            push(&mut heap, &mut nodes, ns, st, HOP, cost, h);
                        }
                    }
                }
            }
        }
    }
    let _ = VIA_STRAIGHT;
    Ok(none(refused))
}
